import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
RESEND_API_KEY = os.getenv("RESEND_API_KEY")

SENDER_EMAIL = os.getenv("SENDER_EMAIL", "onboarding@resend.dev")
TEST_INBOX = os.getenv("TEST_INBOX")

SEND_EMAILS = os.getenv("SEND_EMAILS", "false").lower() == "true"

ENRICH_MODEL = "gpt-4o-mini"
SCORE_MODEL = "gpt-4o-mini"
WRITER_MODEL = "gpt-4o-mini"
