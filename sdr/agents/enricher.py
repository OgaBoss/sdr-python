from agents import Agent

from sdr.config import ENRICH_MODEL
from sdr.schemas import Enrichment
from sdr.tools.web_search import web_search


# TODO: write the enricher prompt yourself.
#
# Inputs the agent will see: a Lead (name, title, company, optionally
# linkedin_url) rendered into the user message by run.py / pipeline.py.
#
# Things worth thinking about as you write this:
#   - When should it call web_search vs. answer from its own knowledge?
#   - How do you stop it from inventing news? (CLAUDE.md: "say 'no news
#     found' rather than invent it")
#   - What does "role_context" mean in your head — what would actually be
#     useful for the writer agent two steps later?
INSTRUCTIONS = "TODO: write me"


enricher = Agent(
    name="Enricher",
    instructions=INSTRUCTIONS,
    model=ENRICH_MODEL,
    tools=[web_search],
    output_type=Enrichment,
)
