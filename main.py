"""
Utopia Studio — Operations Onboarding Agent
Takes a fellow name + start date → produces a structured onboarding checklist,
draft Slack messages per team, and flags overdue items for active fellows.

Integrations:
- Claude API (required) — generates Slack messages and summary
- Google Sheets (optional) — reads fellow roster and task status
- Slack (optional) — posts messages directly to channels
"""

import json
import sys
from datetime import datetime, timedelta
from config import ANTHROPIC_API_KEY
from anthropic import Anthropic
from sheets_integration import fetch_fellows_from_sheet
from slack_integration import send_all_slack_messages

client = Anthropic(api_key=ANTHROPIC_API_KEY)

# --- Studio Knowledge Base ---

ONBOARDING_CHECKLIST = [
    {"task": "KYC completed", "owner": "ops", "days_before_start": 5},
    {"task": "First stipend released", "owner": "ops", "days_before_start": 1},
    {"task": "QDB housing confirmed", "owner": "ops", "days_before_start": 5},
    {"task": "Slack channels created (fellow-facing + studio-only)", "owner": "tech", "days_before_start": 3},
    {"task": "Linear project loaded from template", "owner": "tech", "days_before_start": 3},
    {"task": "Claude.ai project live", "owner": "tech", "days_before_start": 2},
    {"task": "Drive folder structured per template", "owner": "tech", "days_before_start": 2},
    {"task": "Physical welcome kit ready", "owner": "welcome-pack", "days_before_start": 1},
    {"task": "Day-1 schedule sent to fellow", "owner": "welcome-pack", "days_before_start": 1},
]

# Fallback data — used only if Google Sheets is not configured
SIMULATED_FELLOWS = [
    {
        "name": "Sara Al-Kuwari",
        "start_date": "2026-05-25",
        "completed": ["KYC completed", "Slack channels created (fellow-facing + studio-only)"],
    },
    {
        "name": "Omar Rashid",
        "start_date": "2026-05-26",
        "completed": ["KYC completed"],
    },
    {
        "name": "Fatima Noor",
        "start_date": "2026-05-28",
        "completed": [
            "KYC completed",
            "QDB housing confirmed",
            "Slack channels created (fellow-facing + studio-only)",
            "Linear project loaded from template",
            "Claude.ai project live",
            "Drive folder structured per template",
        ],
    },
]


def get_active_fellows():
    """Get active fellows from Google Sheets, or fall back to simulated data."""
    print("[Data] Checking Google Sheets for fellow roster...")
    fellows = fetch_fellows_from_sheet()

    if fellows is not None:
        print(f"[Data] Loaded {len(fellows)} fellows from Google Sheets")
        return fellows, "google_sheets"
    else:
        print("[Data] Google Sheets not configured — using simulated data")
        return SIMULATED_FELLOWS, "simulated"


def calculate_due_dates(start_date_str):
    """Calculate due dates for each checklist item based on fellow start date."""
    start = datetime.strptime(start_date_str, "%Y-%m-%d")
    checklist = []
    for item in ONBOARDING_CHECKLIST:
        due = start - timedelta(days=item["days_before_start"])
        checklist.append({
            "task": item["task"],
            "owner": item["owner"],
            "due_date": due.strftime("%Y-%m-%d"),
            "status": "pending",
        })
    return checklist


def check_overdue(fellows):
    """Check all active fellows for overdue onboarding items."""
    today = datetime.now()
    overdue_items = []
    for fellow in fellows:
        start = datetime.strptime(fellow["start_date"], "%Y-%m-%d")
        for item in ONBOARDING_CHECKLIST:
            due = start - timedelta(days=item["days_before_start"])
            if today > due and item["task"] not in fellow["completed"]:
                overdue_items.append({
                    "fellow": fellow["name"],
                    "task": item["task"],
                    "owner": item["owner"],
                    "due_date": due.strftime("%Y-%m-%d"),
                    "days_overdue": (today - due).days,
                })
    return overdue_items


def run_agent(fellow_name, start_date):
    """Run the full onboarding agent for a new fellow."""

    # Step 1: Get active fellows (Sheets or fallback)
    active_fellows, data_source = get_active_fellows()

    # Step 2: Calculate due dates for the new fellow
    checklist = calculate_due_dates(start_date)

    # Step 3: Check overdue items across all active fellows
    overdue = check_overdue(active_fellows)

    # Step 4: Call Claude API to generate Slack messages and summary
    print("[Agent] Calling Claude API...")
    prompt = f"""You are an operations onboarding agent for Utopia Studio in Doha, Qatar.
Your job is to ensure every new fellow is fully set up by 17:00 Doha time the day before their start date.

A new fellow is joining:
- Name: {fellow_name}
- Start date: {start_date}

Here is their onboarding checklist with calculated due dates:
{json.dumps(checklist, indent=2)}

Here are currently OVERDUE items across all active fellows:
{json.dumps(overdue, indent=2)}

Generate the following as a single valid JSON object (no markdown, no code fences, just raw JSON):

{{
  "checklist": [the checklist above, unchanged],
  "slack_messages": {{
    "ops": "A short Slack message to #ops listing their 3 tasks with due dates for {fellow_name}. Be direct, use bullet points.",
    "tech": "A short Slack message to #tech listing their 4 tasks with due dates for {fellow_name}. Be direct, use bullet points.",
    "welcome_pack": "A short Slack message to #welcome-pack listing their 2 tasks with due dates for {fellow_name}. Be direct, use bullet points."
  }},
  "overdue_alerts": [the overdue items above, unchanged],
  "summary": "One-line status: how many items total, how many overdue across all fellows, who needs immediate attention"
}}

Rules:
- All times are Doha time (UTC+3)
- Slack messages should tag the team and be copy-paste ready
- Be specific with dates, never say "soon" or "ASAP"
- The summary should be one sentence a director can scan in 5 seconds
"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )

    raw_output = response.content[0].text

    try:
        result = json.loads(raw_output)
    except json.JSONDecodeError:
        start_idx = raw_output.find("{")
        end_idx = raw_output.rfind("}") + 1
        if start_idx != -1 and end_idx > start_idx:
            result = json.loads(raw_output[start_idx:end_idx])
        else:
            result = {"raw_output": raw_output, "error": "Could not parse JSON"}

    # Step 5: Post to Slack (if configured)
    print("[Agent] Posting to Slack...")
    slack_result = send_all_slack_messages(result.get("slack_messages", {}))
    result["slack_delivery"] = slack_result

    # Add metadata
    result["metadata"] = {
        "data_source": data_source,
        "fellow": fellow_name,
        "start_date": start_date,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "timezone": "UTC+3 (Doha)",
    }

    return result


def main():
    if len(sys.argv) >= 3:
        fellow_name = sys.argv[1]
        start_date = sys.argv[2]
    else:
        fellow_name = "Ahmad Al-Farsi"
        start_date = "2026-06-01"

    print(f"\n{'='*60}")
    print(f"  UTOPIA OPS AGENT — Onboarding Setup")
    print(f"  Fellow: {fellow_name}")
    print(f"  Start Date: {start_date}")
    print(f"{'='*60}\n")

    result = run_agent(fellow_name, start_date)

    print("\n" + "="*60)
    print("  OUTPUT")
    print("="*60 + "\n")
    print(json.dumps(result, indent=2))

    output_path = "output.json"
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nOutput saved to {output_path}")


if __name__ == "__main__":
    main()
