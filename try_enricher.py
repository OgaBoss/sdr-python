"""Throwaway: run the enricher on the first lead in leads.csv.

    uv run try_enricher.py
"""
import asyncio
import csv

from agents import Runner

from sdr.agents.enricher import enricher
from sdr.schemas import Lead


def load_first_lead(path: str = "leads.csv") -> Lead:
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        row = next(reader)
    return Lead(**row)


def render_lead(lead: Lead) -> str:
    parts = [
        f"Name: {lead.name}",
        f"Title: {lead.title}",
        f"Company: {lead.company}",
    ]
    if lead.linkedin_url:
        parts.append(f"LinkedIn: {lead.linkedin_url}")
    return "\n".join(parts)


async def main() -> None:
    lead = load_first_lead()
    print(f"Enriching: {lead.name} @ {lead.company}\n")

    result = await Runner.run(enricher, input=render_lead(lead))

    # Show what the agent actually did: every tool call and its arguments.
    print("--- Tool calls ---")
    tool_calls = 0
    for item in result.new_items:
        if item.type == "tool_call_item":
            tool_calls += 1
            raw = item.raw_item
            name = getattr(raw, "name", "?")
            args = getattr(raw, "arguments", "")
            print(f"  [{tool_calls}] {name}({args})")
    print(f"Total tool calls: {tool_calls}\n")

    enrichment = result.final_output
    print("--- Enrichment ---")
    print(enrichment.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
