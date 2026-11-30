import os
from datetime import date
from urllib.parse import urlparse

import httpx

from mailroom.issue import Issue
from mailroom.subscribers import Subscriber

COMPANY_ADDRESS = "C2-48, Icon Valley, Raiwind road, Lahore"
UNSUBSCRIBE_URL = "https://mezbanpos.com/unsubscribe"
_FROM = "onboarding@resend.dev"
_ALLOWED_DOMAINS = ("@example.com", "@resend.dev")


def send_one(issue: Issue, to: str) -> dict[str, str]:
    base_url = os.getenv("RESEND_API_URL", "http://localhost:4000")
    api_key = os.getenv("RESEND_API_KEY", "re_practice")

    if urlparse(base_url).hostname != "localhost":
        raise ValueError(f"Refusing to send: {base_url} is not localhost")

    if not any(to.endswith(d) for d in _ALLOWED_DOMAINS):
        raise ValueError(
            f"Refusing to send to {to}: recipient must end with @example.com or @resend.dev"
        )

    headers = {"Authorization": f"Bearer {api_key}"}
    try:
        with httpx.Client() as client:
            post_resp = client.post(
                f"{base_url}/emails",
                headers=headers,
                json={"from": _FROM, "to": to, "subject": issue.subject, "text": issue.body},
            )
            if post_resp.status_code == 422:
                raise ValueError(post_resp.json()["message"])
            email_id: str = post_resp.json()["id"]
            get_resp = client.get(f"{base_url}/emails/{email_id}", headers=headers)
            if get_resp.status_code == 404:
                raise ValueError(f"unknown email id: {email_id}")
            email_status: str = get_resp.json()["status"]
    except httpx.ConnectError:
        raise ValueError(
            "Practice server is not running. Start it with: npx emulate start --service resend"
        )

    return {
        "status_code": str(post_resp.status_code),
        "id": email_id,
        "email_status": email_status,
    }


def make_plan(
    subscribers: list[Subscriber],
    issue: Issue,
    run_date: date,
) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for s in subscribers:
        body = issue.personalize(s.first_name)
        body = body.replace("{{unsubscribe_url}}", UNSUBSCRIBE_URL)
        body = body.replace("{{address}}", COMPANY_ADDRESS)
        entries.append({
            "to": s.email,
            "subject": issue.subject,
            "body": body,
            "run_date": run_date.isoformat(),
        })
    return entries
