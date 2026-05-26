# SDR Agent — Python Build Plan

A weekend-scoped portfolio project. Build an SDR agent that reads leads from a CSV, enriches each one, scores fit, and drafts a personalized first-touch email. Send via Resend to your own inbox.

This is the Python implementation. A separate Next.js + Mastra implementation will be built using the same feature set and the same leads CSV so you can write a head-to-head blog post.

---

## 1. What it does (the feature set)

1. **Load leads** from a local `leads.csv`
2. **Enrich** each lead — web search for recent company news and role context
3. **Score** each lead — LLM returns a 1–10 fit score with a one-line reason
4. **Write** a personalized cold email per lead (subject + body)
5. **Send** the email via Resend to your own test inbox (toggleable)
6. **Output** a results CSV with score, reason, and email — plus print to stdout

Explicitly out of scope for this weekend: multi-step sequences, reply handling, meeting booking, CRM sync. These are the "v2" blog post.

---

## 2. Tech stack

| Concern | Choice | Why |
|---|---|---|
| Package manager | `uv` | Fast installs, manages venv + Python version + lockfile in one tool |
| Agent framework | OpenAI Agents SDK (`openai-agents`) | What you used in the course |
| LLM | `gpt-4o-mini` for cheap calls, `gpt-4o` for the writer | Cost-conscious |
| Web search | Tavily (`tavily-python`) | 1,000 free searches/mo, clean API |
| Email | Resend (`resend`) | Generous free tier, no DNS setup needed if sending to your own Gmail |
| Structured output | Pydantic | Standard with Agents SDK |
| CSV / data | Built-in `csv` module or `pandas` | Either works; `csv` is lighter |
| Config | `python-dotenv` | Reads `.env` |
| Async | `asyncio` | Agents SDK is async-first |

---

## 3. Repo layout

```
sdr-python/
├── README.md
├── pyproject.toml          # uv-managed: deps, project metadata, Python version
├── uv.lock                 # uv lockfile — commit this
├── .python-version         # pinned Python (created by uv)
├── .venv/                  # created automatically by uv (gitignored)
├── .env.example
├── .gitignore
├── leads.csv               # input
├── results.csv             # output (created at runtime)
├── run.py                  # entry point: `uv run run.py`
└── sdr/
    ├── __init__.py
    ├── config.py           # loads env vars, defines model names
    ├── schemas.py          # Pydantic models for Lead, Enrichment, Score, Email, Result
    ├── tools/
    │   ├── __init__.py
    │   ├── web_search.py   # Tavily tool wrapper
    │   └── email_sender.py # Resend wrapper
    ├── agents/
    │   ├── __init__.py
    │   ├── enricher.py     # researches the lead
    │   ├── scorer.py       # rates fit
    │   └── writer.py       # generates the email
    └── pipeline.py         # orchestrates: csv → enrich → score → write → send
```

---

## 4. Dependencies (with uv)

If you don't have `uv` yet:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
# or: brew install uv
```

Bootstrap the project:

```bash
mkdir sdr-python && cd sdr-python
uv init --python 3.12
uv add openai-agents openai pydantic python-dotenv tavily-python resend
```

That creates `pyproject.toml`, `uv.lock`, `.python-version`, and a `.venv/` automatically. No need to activate the venv manually — `uv run` handles it.

Your `pyproject.toml` will end up looking roughly like this (uv writes it for you):

```toml
[project]
name = "sdr-python"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "openai-agents>=0.1.0",
    "openai>=1.50.0",
    "pydantic>=2.0",
    "python-dotenv>=1.0",
    "tavily-python>=0.5.0",
    "resend>=2.0",
]
```

Common commands you'll use:

```bash
uv add <package>       # add a dependency
uv remove <package>    # remove a dependency
uv run run.py          # run the script in the project's venv
uv run python -m sdr   # run a module
uv sync                # install everything from the lockfile (e.g. after clone)
uv lock --upgrade      # upgrade locked versions
```

Commit `pyproject.toml` and `uv.lock`. Add `.venv/` to `.gitignore`.

---

## 5. Environment variables

`.env.example`:

```
OPENAI_API_KEY=sk-...
TAVILY_API_KEY=tvly-...
RESEND_API_KEY=re_...

# Where the agent "sends from" and "to" during dev
SENDER_EMAIL=onboarding@resend.dev    # Resend's default — no domain setup needed
TEST_INBOX=your.email@gmail.com

# Toggle real send vs dry-run
SEND_EMAILS=false
```

Sign up:
- OpenAI: https://platform.openai.com
- Tavily: https://tavily.com (free)
- Resend: https://resend.com (free; use `onboarding@resend.dev` as sender to skip DNS setup — you can only send to your own verified address)

---

## 6. Data shapes (Pydantic schemas)

`sdr/schemas.py`:

```python
from pydantic import BaseModel, Field
from typing import Literal

class Lead(BaseModel):
    first_name: str
    last_name: str
    email: str
    title: str
    company: str
    company_domain: str
    linkedin_url: str | None = None

class Enrichment(BaseModel):
    company_summary: str = Field(description="2-3 sentence company description")
    recent_news: list[str] = Field(description="Up to 3 recent newsworthy items, with dates if found")
    role_context: str = Field(description="What this person likely cares about given their title")
    likely_pain_points: list[str] = Field(description="2-3 pain points relevant to our offer")

class Score(BaseModel):
    fit_score: int = Field(ge=1, le=10, description="Overall fit, 1=worst, 10=best")
    reason: str = Field(description="One sentence explaining the score")
    category: Literal["hot", "warm", "cold"]

class Email(BaseModel):
    subject: str = Field(max_length=80)
    body: str = Field(description="Plain text email, 80-120 words, no markdown")

class Result(BaseModel):
    lead: Lead
    enrichment: Enrichment
    score: Score
    email: Email
    sent: bool = False
```

---

## 7. The three agents

### 7a. Enricher agent (`sdr/agents/enricher.py`)

**Purpose:** Given a Lead, return an Enrichment.

**Tools:** `web_search` (Tavily wrapped as an Agents SDK function tool).

**Prompt sketch:**

> You are a B2B research analyst. Given a prospect (name, title, company), use web_search to find: (1) what the company does and its size/stage, (2) up to 3 recent news items (last 6 months), (3) what someone in this role typically cares about, (4) 2–3 pain points your product could address.
>
> Run 2–4 searches max. Return the structured Enrichment object. If you can't find news, say so honestly — don't fabricate.

**Output type:** `Enrichment`

### 7b. Scorer agent (`sdr/agents/scorer.py`)

**Purpose:** Given a Lead + Enrichment, return a Score.

**Tools:** none — pure reasoning.

**Prompt sketch:**

> You score sales prospects for an [ICP description — e.g., "AI dev tools company selling to engineering leaders at 50–500-person SaaS companies"]. Given a lead and enrichment data, return:
> - fit_score (1–10): consider title relevance, company size signals, recent triggers (funding, hiring, product launches)
> - reason: one sentence
> - category: hot (8–10), warm (5–7), cold (1–4)
>
> Be skeptical. Most prospects are 4–6. Reserve 8+ for clear ICP matches with a recent trigger.

**Output type:** `Score`

### 7c. Writer agent (`sdr/agents/writer.py`)

**Purpose:** Given a Lead + Enrichment + Score, generate an email.

**Tools:** none.

**Prompt sketch:**

> You write cold outbound emails that get replies. Given lead + enrichment + score, write a first-touch email.
>
> Rules:
> - 80–120 words. Shorter is better.
> - Subject under 60 chars, no clickbait.
> - Open with a specific reference to something from enrichment (recent news, role challenge) — NOT a generic compliment.
> - One clear value claim tied to a pain point.
> - One soft CTA (e.g., "worth a 15-min look?").
> - No "I hope this email finds you well." No "circling back." No emojis.
> - Plain text. No markdown. No links unless asked.
>
> If the score is "cold," write a shorter, lower-pressure email — don't oversell.

**Output type:** `Email`

---

## 8. Tools

### 8a. Tavily web search (`sdr/tools/web_search.py`)

```python
from agents import function_tool
from tavily import TavilyClient
import os

client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

@function_tool
def web_search(query: str) -> str:
    """Search the web. Returns top results as a string with title, url, snippet."""
    response = client.search(query=query, max_results=5, search_depth="basic")
    results = response.get("results", [])
    return "\n\n".join(
        f"{r['title']}\n{r['url']}\n{r['content']}" for r in results
    )
```

### 8b. Resend email sender (`sdr/tools/email_sender.py`)

```python
import resend
import os

resend.api_key = os.getenv("RESEND_API_KEY")

def send_email(to: str, subject: str, body: str) -> dict:
    """Plain function, not an agent tool — called by the pipeline, not the writer."""
    return resend.Emails.send({
        "from": os.getenv("SENDER_EMAIL"),
        "to": to,
        "subject": subject,
        "text": body,
    })
```

Note: keep `send_email` out of the writer agent. Writers shouldn't be able to send; the pipeline decides whether to send based on `SEND_EMAILS` env flag and score threshold.

---

## 9. Pipeline (`sdr/pipeline.py`)

Pseudocode for what `run.py` does:

```
1. Load leads from leads.csv → list[Lead]
2. For each lead (async, with concurrency limit of 3):
     a. enrichment = await Runner.run(enricher_agent, input=lead.json())
     b. score = await Runner.run(scorer_agent, input=lead+enrichment)
     c. email = await Runner.run(writer_agent, input=lead+enrichment+score)
     d. if SEND_EMAILS and score.fit_score >= 6:
          send_email(TEST_INBOX, email.subject, email.body)
          result.sent = True
     e. yield Result
3. Write results.csv with all fields
4. Print summary: how many hot/warm/cold, how many sent
```

Use `asyncio.Semaphore(3)` to avoid rate limits.

---

## 10. Hour-by-hour Saturday plan (~8 hours)

| Hour | Goal | Done when |
|---|---|---|
| 0:00 – 0:45 | `uv init`, `uv add` deps, `.env`, hello-world Agents SDK call via `uv run` | A script prints "hi" from `gpt-4o-mini` |
| 0:45 – 2:00 | Schemas + Tavily tool wired into a working enricher agent | Run the enricher on one hardcoded lead; valid `Enrichment` printed |
| 2:00 – 3:00 | Scorer agent with structured output | One full lead enriches + scores end-to-end |
| 3:00 – 4:30 | Writer agent (this prompt is the hard part — iterate) | Email reads like a human wrote it, not GPT |
| 4:30 – 5:30 | CSV loader + pipeline loop with async concurrency | Run on 3 leads end-to-end, results.csv written |
| 5:30 – 6:30 | Resend integration + SEND_EMAILS flag | Test email lands in your Gmail |
| 6:30 – 7:30 | Run on the full 10-lead sample, fix breakages | Clean run, all 10 leads have results |
| 7:30 – 8:00 | README with run instructions + a few sample outputs | Repo is push-ready |

**Lunch around hour 4. Don't skip — the writer prompt needs a fresh brain.**

---

## 11. Things that will eat time if you're not careful

- **Agents SDK output types.** If your Pydantic model doesn't match what the LLM returns, the agent retries silently and eats tokens. Start with a tiny model, log raw output, then add fields.
- **Tavily returning junk.** Some queries return navigation/footer text. Filter to results where `content` length > 100 chars before passing back.
- **Resend's free tier locks sender domain.** Use `onboarding@resend.dev` as `SENDER_EMAIL` — it only lets you send to the email you signed up with. That's fine for this project.
- **Async/await mistakes.** `Runner.run()` is async. If you forget `await`, you'll get a coroutine printed instead of a result. Looks confusing.
- **Rate limits.** OpenAI free tier is fine for 10 leads. Tavily free tier is fine. Resend is 100/day. You won't hit any of these.

---

## 12. Testing approach

Don't bother with formal unit tests for a weekend project. Do this instead:

- Keep a `test_leads.csv` with 2–3 leads while iterating
- Add a `--limit N` flag to `run.py` so you can test on 1 lead at a time
- Log every agent's raw output to `logs/` during dev — invaluable for debugging prompts
- After Saturday's build, manually inspect every result in `results.csv` — does the email actually reference the enrichment? If not, the prompt is wrong.

---

## 13. README outline (write this last)

1. What this does (2 sentences)
2. Architecture diagram (the 3 agents + tools)
3. Setup (clone, `uv sync`, env vars, `uv run run.py`)
4. Sample output (paste one real result)
5. Design choices (why Agents SDK, why these 3 agents)
6. Known limitations (no reply handling, no sequences, sender domain limits)
7. Link to the Next.js version + your blog post

---

## 14. Stretch goals (only if you finish Saturday early)

- Add a `--ICP="..."` CLI flag that overrides the scorer's prompt
- Cache enrichments to disk so re-runs are instant
- Log all token usage and total cost per lead

---

## 15. What to capture for the blog post

While building, jot notes on:

- Lines of code for the agent framework boilerplate
- How long Tavily + Resend integrations took
- What the Agents SDK does well (type safety with Pydantic, tracing)
- What annoyed you (async ergonomics, structured output retries, etc.)
- Total OpenAI cost for a full run

You'll compare these against the Next.js version directly.
