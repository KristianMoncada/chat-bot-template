"""Save leads (people who left their contact info) so the client can follow up.

Two places a lead can go:
  1. A file on the server (data/leads.jsonl), one lead per line. Easy to test locally.
     Note: on Railway the disk is wiped on every redeploy unless you add a Volume,
     so for real clients also use option 2.
  2. A webhook URL (LEAD_WEBHOOK_URL in .env). A webhook is just a web address that
     accepts data. Zapier, Make, Slack and Google Sheets (via Apps Script) can all give
     you one, so each lead can become an email, a Slack message or a spreadsheet row.
"""

import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def save_lead(lead: dict, business_name: str) -> None:
    lead = {
        **lead,
        "business": business_name,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    data_dir = Path(os.getenv("DATA_DIR", "data"))
    data_dir.mkdir(parents=True, exist_ok=True)
    with (data_dir / "leads.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(lead) + "\n")

    webhook = os.getenv("LEAD_WEBHOOK_URL")
    if webhook:
        try:
            req = urllib.request.Request(
                webhook,
                data=json.dumps(lead).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=10)
        except Exception as e:  # never crash the chat because a webhook is down
            print(f"[leads] webhook failed: {e}")
