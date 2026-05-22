"""
Google Sheets Integration
Reads the fellow roster from a shared Google Sheet.

Expected sheet format (first row is headers):
| Fellow | Start Date | KYC | Stipend | Housing | Slack Channels | Linear Project | Claude Project | Drive Folder | Status |

- Start Date column: YYYY-MM-DD format (plain text, not date-formatted)
- Task columns: "Done" = completed, "Pending" or blank = not done
"""

import os
import gspread
from google.oauth2.service_account import Credentials
from config import GOOGLE_SHEETS_CREDENTIALS_FILE, GOOGLE_SHEET_ID

# Maps sheet column headers to full task names used by the agent
COLUMN_TO_TASK = {
    "KYC": "KYC completed",
    "Stipend": "First stipend released",
    "Housing": "QDB housing confirmed",
    "Slack Channels": "Slack channels created (fellow-facing + studio-only)",
    "Linear Project": "Linear project loaded from template",
    "Claude Project": "Claude.ai project live",
    "Drive Folder": "Drive folder structured per template",
}


def connect_to_sheets():
    """Authenticate and return the Google Sheets client."""
    if not os.path.exists(GOOGLE_SHEETS_CREDENTIALS_FILE):
        return None

    scopes = [
        "https://www.googleapis.com/auth/spreadsheets.readonly",
        "https://www.googleapis.com/auth/drive.readonly",
    ]
    credentials = Credentials.from_service_account_file(
        GOOGLE_SHEETS_CREDENTIALS_FILE, scopes=scopes
    )
    client = gspread.authorize(credentials)
    return client


def serial_to_date(serial):
    """Convert Google Sheets date serial number to YYYY-MM-DD string."""
    from datetime import datetime, timedelta
    base_date = datetime(1899, 12, 30)
    try:
        serial_int = int(serial)
        result = base_date + timedelta(days=serial_int)
        return result.strftime("%Y-%m-%d")
    except (ValueError, TypeError):
        return str(serial)


def fetch_fellows_from_sheet():
    """
    Fetch active fellows and their onboarding status from Google Sheets.
    Returns a list of dicts: [{"name": ..., "start_date": ..., "completed": [...]}]
    Returns None if Sheets is not configured.
    """
    if not GOOGLE_SHEET_ID:
        return None

    client = connect_to_sheets()
    if not client:
        return None

    try:
        sheet = client.open_by_key(GOOGLE_SHEET_ID)
        worksheet = sheet.sheet1
        records = worksheet.get_all_records()

        fellows = []
        for row in records:
            name = str(row.get("Fellow", "")).strip()
            start_date_raw = row.get("Start Date", "")

            if not name:
                continue

            # Handle date serial numbers or text dates
            if isinstance(start_date_raw, (int, float)):
                start_date = serial_to_date(start_date_raw)
            else:
                start_date = str(start_date_raw).strip()

            if not start_date:
                continue

            completed = []
            for col_header, task_name in COLUMN_TO_TASK.items():
                value = str(row.get(col_header, "")).strip().lower()
                if value in ("done", "yes", "true", "1", "complete", "completed"):
                    completed.append(task_name)

            fellows.append({
                "name": name,
                "start_date": start_date,
                "completed": completed,
            })

        return fellows

    except Exception as e:
        print(f"[Sheets] Error fetching data: {e}")
        return None
