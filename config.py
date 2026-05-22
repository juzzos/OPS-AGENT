import os
from dotenv import load_dotenv

load_dotenv()

# Required
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
if not ANTHROPIC_API_KEY:
    raise ValueError("Missing ANTHROPIC_API_KEY. Copy .env.example to .env and add your key.")

# Optional — Google Sheets
GOOGLE_SHEETS_CREDENTIALS_FILE = os.getenv("GOOGLE_SHEETS_CREDENTIALS_FILE", "credentials.json")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")

# Optional — Slack
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN", "")
SLACK_CHANNEL_OPS = os.getenv("SLACK_CHANNEL_OPS", "#ops")
SLACK_CHANNEL_TECH = os.getenv("SLACK_CHANNEL_TECH", "#tech")
SLACK_CHANNEL_WELCOME = os.getenv("SLACK_CHANNEL_WELCOME", "#welcome-pack")
