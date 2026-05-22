"""
Slack Integration
Posts onboarding messages directly to Slack channels.
"""

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from config import SLACK_BOT_TOKEN, SLACK_CHANNEL_OPS, SLACK_CHANNEL_TECH, SLACK_CHANNEL_WELCOME


def get_slack_client():
    """Return a Slack client if token is configured, else None."""
    if not SLACK_BOT_TOKEN:
        return None
    return WebClient(token=SLACK_BOT_TOKEN)


def post_to_slack(channel, message):
    """Post a message to a Slack channel. Returns True on success."""
    client = get_slack_client()
    if not client:
        return False

    try:
        client.chat_postMessage(channel=channel, text=message)
        return True
    except SlackApiError as e:
        print(f"[Slack] Error posting to {channel}: {e.response['error']}")
        return False


def send_all_slack_messages(slack_messages):
    """
    Send all onboarding Slack messages to their respective channels.
    slack_messages: dict with keys 'ops', 'tech', 'welcome_pack'
    Returns a dict showing which channels were sent successfully.
    """
    client = get_slack_client()
    if not client:
        return {"status": "skipped", "reason": "No SLACK_BOT_TOKEN configured"}

    results = {}

    channel_map = {
        "ops": SLACK_CHANNEL_OPS,
        "tech": SLACK_CHANNEL_TECH,
        "welcome_pack": SLACK_CHANNEL_WELCOME,
    }

    for key, channel in channel_map.items():
        message = slack_messages.get(key, "")
        if message:
            success = post_to_slack(channel, message)
            results[key] = {"channel": channel, "sent": success}
        else:
            results[key] = {"channel": channel, "sent": False, "reason": "No message"}

    return {"status": "sent", "details": results}
