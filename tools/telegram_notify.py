import httpx
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

BASE_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

def send_message(text:str)->bool:
    """send a plain text message to the engineer's telegram"""
    try:
        resp=httpx.post(
            f"{BASE_URL}/sendMessage",
            json={
                "chat_id":TELEGRAM_CHAT_ID,
                "text":text,
                "parse_mode":"Markdown"
            },
            timeout=10
        )
        return resp.json().get("ok",False)
    except Exception as e:
        print(f"[Telgram] Falied to send message:{e}")
        return False
    

def send_approval_request(incident_id: str, summary: str, severity: str,
                           recommended_fix: str, causes: list[dict]) -> bool:
    """
    sends the HITL approval message to the engineer.
    Engineer replies via the streamlit UI(not telegram)-
    Telegram is notification only
    """
    causes_text = "\n".join([
        f"  {i+1}. {c['cause']} (Confidence: {c['confidence']}%)"
        for i, c in enumerate(causes[:3])
    ])
    message = f"""
🚨 *IncidentIQ — Human Approval Required*

*Incident ID:* `{incident_id}`
*Severity:* `{severity}`

*Summary:*
{summary}

*Top Probable Causes:*
{causes_text}

*Recommended Fix:*
{recommended_fix}

⬇️ *Open the IncidentIQ dashboard to Approve or Reject this remediation.*
"""
    return send_message(message.strip())


def send_resolution_update(incident_id: str, status: str, action: str) -> bool:
    """Notify engineer after remediation completes."""
    emoji = "✅" if status == "SUCCESS" else "❌"
    message = f"""
{emoji} *Incident `{incident_id}` — Remediation {status}*

*Action taken:* {action}

Post-mortem report is now available on the dashboard.
"""
    return send_message(message.strip())
