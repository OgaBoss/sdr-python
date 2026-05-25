# CLAUDE.md — SDR Agent (Python)

Context for Claude Code working in this repo. Read this fully before writing code.

## What this project is

A weekend-scoped portfolio SDR (sales development rep) agent. It reads leads from a CSV, enriches each one with web research, scores fit, drafts a personalized cold email, and optionally sends it via Resend to the developer's own test inbox.

There is a **sibling project** built in Next.js + Mastra with the identical feature set. The goal is a head-to-head blog post comparing the two stacks, so keep this implementation clean and idiomatic rather than clever.

## Working style (important)

The developer is building this **to learn**, not to ship fast. Therefore:

- **Scaffold boilerplate freely**: project setup, folder structure, config, the Tavily and Resend tool wiring, CSV loading, the async pipeline plumbing.
- **Do NOT write the agent prompts or the core scoring/writing logic end-to-end.** Instead, propose a draft, explain the reasoning, and let the developer refine. The prompt engineering is where the learning lives.
- When you implement something non-obvious, **explain what you did and why** in a sentence or two, rather than silently generating.
- Prefer small, reviewable commits over large drops of code.

If the developer overrides this and asks you to just write it, that's fine — but default to the above.

## Tech stack

- **Package manager: `uv`** — always. Never `pip install` or `python -m venv` directly.
  - `uv add <pkg>` to add deps, `uv run <script>` to run, `uv sync` to install from lock.
  - Commit `pyproject.toml` and `uv.lock`. `.venv/` is gitignored.
- **Python 3.12**
- **Agent framework: OpenAI Agents SDK** (`openai-agents`)
- **Web search: Tavily** (`tavily-python`)
- **Email: Resend** (`resend`)
- **Structured output: Pydantic v2**
- **Async: `asyncio`** (Agents SDK is async-first)
- **Models:** `gpt-4o-mini` for enrich/score, `gpt-4o` for the email writer.

## Architecture

Three single-purpose agents, run in sequence per lead:

1. **Enricher** — input: a Lead. Uses a `web_search` tool (Tavily). Output: `Enrichment` (company summary, recent news, role context, pain points).
2. **Scorer** — input: Lead + Enrichment. No tools, pure reasoning. Output: `Score` (1–10, reason, hot/warm/cold).
3. **Writer** — input: Lead + Enrichment + Score. No tools. Output: `Email` (subject, body). 80–120 words, plain text.

A `pipeline.py` orchestrates: `csv → enrich → score → write → (optional) send`, with an `asyncio.Semaphore(3)` concurrency cap.

## Key constraints — do not violate

- **The Writer agent must NOT have email-sending ability.** Sending is a plain function in `pipeline.py`, gated by the `SEND_EMAILS` env flag AND a score threshold (`fit_score >= 6`). Agents draft; the pipeline decides whether to send.
- **Never fabricate enrichment data.** The enricher prompt must instruct the model to say "no news found" rather than invent it.
- **Resend free tier locks the sender domain.** Use `onboarding@resend.dev` as `SENDER_EMAIL`; it can only send to the developer's own verified address. This is expected, not a bug.
- **Default `SEND_EMAILS=false`.** Real sends are opt-in.

## Directory layout (target)

```
sdr-python/
├── pyproject.toml, uv.lock, .python-version
├── .env (gitignored), .env.example
├── leads.csv, results.csv
├── run.py                  # entry: `uv run run.py`
└── sdr/
    ├── config.py           # env vars, model names
    ├── schemas.py          # Pydantic: Lead, Enrichment, Score, Email, Result
    ├── tools/web_search.py # Tavily @function_tool
    ├── tools/email_sender.py
    └── agents/{enricher,scorer,writer}.py
    └── pipeline.py
```

## Commands

```bash
uv run run.py                  # full pipeline
uv run run.py --limit 1        # test on a single lead
uv add <package>               # add a dependency
uv sync                        # install from lockfile after clone
```

## Env vars (.env)

`OPENAI_API_KEY`, `TAVILY_API_KEY`, `RESEND_API_KEY`, `SENDER_EMAIL` (default `onboarding@resend.dev`), `TEST_INBOX`, `SEND_EMAILS` (default `false`).

## Gotchas to watch for

- Pydantic output schema mismatches cause silent agent retries — start with a minimal model, log raw output, expand.
- Tavily sometimes returns nav/footer junk — filter results with `content` length > 100 chars.
- Forgetting `await` on `Runner.run()` prints a coroutine instead of a result.

## Reference

The full build plan (hour-by-hour schedule, prompt sketches, code snippets) lives in `SDR-Agent-Python-Plan.md` in the parent Cowork project folder. Copy it into `docs/PLAN.md` here if you want it version-controlled alongside the code.
