# Utopia Ops Onboarding Agent

**One-line:** An AI agent that reads the fellow roster from Google Sheets, generates onboarding checklists with due dates, posts Slack messages to each responsible team, and flags overdue items — so zero onboarding tasks are chased manually.

## How to Run

### Step 1: Install Python
Download and install Python from [python.org](https://www.python.org/downloads/). During installation, check the box that says **"Add Python to PATH"**.

### Step 2: Download the project
Download or clone the project folder. Open PowerShell, then navigate to the folder:
```powershell
cd C:\Users\YourName\Downloads\utopia-ops-agent
```

### Step 3: Install dependencies
```powershell
pip install -r requirements.txt
```

### Step 4: Create your .env file
```powershell
[System.IO.File]::WriteAllText("$PWD\.env", "ANTHROPIC_API_KEY=your-api-key-here", [System.Text.UTF8Encoding]::new($false))
```
or 
```powershell
[System.IO.File]::WriteAllText("$PWD\.env", "ANTHROPIC_API_KEY=your-api-key-here`nGOOGLE_SHEETS_CREDENTIALS_FILE=credentials.json`nGOOGLE_SHEET_ID=`nSLACK_BOT_TOKEN=xoxb-your-slack-bot-token`nSLACK_CHANNEL_OPS=#ops`nSLACK_CHANNEL_TECH=#tech`nSLACK_CHANNEL_WELCOME=#welcome-pack", [System.Text.UTF8Encoding]::new($false))
```
Replace `your-api-key-here` with your actual API key from [console.anthropic.com](https://console.anthropic.com/).

### Step 5: Run the agent
```powershell
python main.py
```

Or with a custom fellow name and start date:
```powershell
python main.py "Layla Hassan" "2026-06-15"
```

### Step 6: View output
The agent prints results to the terminal and saves them to `output.json` in the same folder.

---

## Optional: Google Sheets Integration

This lets the agent read real fellow data instead of using simulated data.

### Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or use an existing one)
3. Enable the **Google Sheets API** and **Google Drive API**
4. Go to **Credentials** → **Create Credentials** → **Service Account**
5. Download the JSON key file and save it as `credentials.json` in the project folder
6. Create a Google Sheet with this format:

| Fellow Name | Start Date | KYC completed | QDB housing confirmed | First stipend released | Slack channels created | Linear project loaded | Claude.ai project live | Drive folder structured | Welcome kit ready | Day-1 schedule sent |
|---|---|---|---|---|---|---|---|---|---|---|
| Sara Al-Kuwari | 2026-05-25 | done | | | done | | | | | |
| Omar Rashid | 2026-05-26 | done | | | | | | | | |

7. Share the sheet with the service account email (found in `credentials.json` under `client_email`)
8. Copy the Sheet ID from the URL: `https://docs.google.com/spreadsheets/d/SHEET_ID_HERE/edit`
9. Add to your `.env`:
```
GOOGLE_SHEETS_CREDENTIALS_FILE=credentials.json
GOOGLE_SHEET_ID=your-sheet-id-here
```

### Task columns
- Use `done`, `yes`, `complete`, or `true` to mark a task as finished
- Leave blank or write anything else for pending items

---

## Optional: Slack Integration

This lets the agent post messages directly to your Slack channels.

### Setup

1. Go to [api.slack.com/apps](https://api.slack.com/apps) → **Create New App** → **From scratch**
2. Name it `Utopia Ops Agent`, pick your workspace
3. Go to **OAuth & Permissions** → add these Bot Token Scopes:
   - `chat:write`
   - `chat:write.public`
4. Click **Install to Workspace** and approve
5. Copy the **Bot User OAuth Token** (starts with `xoxb-`)
6. Add to your `.env`:
```
SLACK_BOT_TOKEN=xoxb-your-token-here
SLACK_CHANNEL_OPS=#ops
SLACK_CHANNEL_TECH=#tech
SLACK_CHANNEL_WELCOME=#welcome-pack
```

Replace channel names with your actual Slack channels.

---

## What It Does

1. **Reads fellow data** from Google Sheets (or uses simulated data if not configured)
2. **Calculates due dates** for all 9 onboarding items based on studio process
3. **Calls Claude API** to generate:
   - Structured JSON checklist with owners and deadlines
   - Copy-paste-ready Slack messages for ops, tech, and welcome-pack teams
   - Overdue alerts for all currently-active fellows
   - One-line summary for leadership
4. **Posts to Slack** (if configured) — messages go directly to the right channels

## Tools/APIs Called

| Integration | Purpose | Required? |
|---|---|---|
| **Anthropic Claude API** | Generates Slack messages and summary | Yes |
| **Google Sheets API** | Reads fellow roster and task completion status | Optional |
| **Slack API** | Posts onboarding messages to team channels | Optional |

Output format: **JSON** — readable by downstream agents in Utopia OS

## Prompt Used

The agent uses a single prompt that:
- Provides studio onboarding context (9 checklist items, 3 owner teams)
- Injects the calculated due dates and overdue status
- Instructs Claude to output structured JSON with specific fields
- Enforces Doha time (UTC+3) and direct communication style

See `main.py` → `run_agent()` for the full prompt.

## Architecture

```
┌─────────────────────┐
│ Google Sheets        │  (fellow roster + task status)
│ (or simulated data) │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Calculate due dates  │  (pure Python)
│ + check overdue     │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Claude API call      │  (generates Slack drafts + summary)
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Slack API            │  (posts to #ops, #tech, #welcome-pack)
│ (or prints drafts)  │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ JSON output          │  → saved to output.json / next agent
└─────────────────────┘
```

## Sample Input

```powershell
python main.py "Ahmad Al-Farsi" "2026-06-01"
```

## Output

Structured JSON saved to `output.json`. Includes: checklist, Slack messages, overdue alerts, summary, and metadata showing data source and timestamp.
