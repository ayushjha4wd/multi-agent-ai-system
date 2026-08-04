"""
Notification tool stubs (Mini Challenge #6: "Slack or email notifications").

These are wired into the Report Agent's output step but are intentionally
no-op unless the relevant environment variables are configured, so the
project runs out of the box without requiring real Slack/SMTP credentials.
Fill in a .env (see .env.example) to activate either channel.
"""

from __future__ import annotations

import os
import smtplib
from email.mime.text import MIMEText
from typing import Optional

import requests


def notify_slack(message: str) -> str:
    webhook_url = os.environ.get("SLACK_WEBHOOK_URL")
    if not webhook_url:
        return "Slack not configured (set SLACK_WEBHOOK_URL) -- skipped."
    try:
        resp = requests.post(webhook_url, json={"text": message}, timeout=10)
        return "Slack notification sent." if resp.ok else f"Slack error: {resp.status_code}"
    except requests.RequestException as exc:
        return f"Slack notification failed: {exc}"


def notify_email(subject: str, body: str, to_addr: Optional[str] = None) -> str:
    host = os.environ.get("SMTP_HOST")
    user = os.environ.get("SMTP_USER")
    password = os.environ.get("SMTP_PASSWORD")
    to_addr = to_addr or os.environ.get("NOTIFY_EMAIL_TO")

    if not all([host, user, password, to_addr]):
        return "Email not configured (set SMTP_HOST/SMTP_USER/SMTP_PASSWORD/NOTIFY_EMAIL_TO) -- skipped."

    try:
        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = user
        msg["To"] = to_addr

        port = int(os.environ.get("SMTP_PORT", "587"))
        with smtplib.SMTP(host, port, timeout=10) as server:
            server.starttls()
            server.login(user, password)
            server.sendmail(user, [to_addr], msg.as_string())
        return "Email notification sent."
    except Exception as exc:
        return f"Email notification failed: {exc}"
