"""Smoke test: prove the OpenAI Agents SDK works end-to-end.

    uv run hello_sdk.py

Delete this file once Checkpoint 2 (enricher) is running cleanly.
"""
import asyncio

from agents import Agent, Runner

from sdr.config import ENRICH_MODEL


hello_agent = Agent(
    name="Hello",
    instructions="You are a friendly tester. Reply with exactly one short sentence.",
    model=ENRICH_MODEL,
)


async def main() -> None:
    result = await Runner.run(hello_agent, input="Say hi and tell me which model you are.")
    print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())