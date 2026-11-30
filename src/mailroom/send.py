import asyncio
import hashlib
import json
import os
import time
from datetime import date
from urllib.parse import urlparse

import httpx

from mailroom.issue import Issue
from mailroom.subscribers import Subscriber

COMPANY_ADDRESS = "C2-48, Icon Valley, Raiwind road, Lahore"
UNSUBSCRIBE_URL = "https://mezbanpos.com/unsubscribe"
_FROM = "onboarding@resend.dev"
_ALLOWED_DOMAINS = ("@example.com", "@resend.dev")
_MAX_TRIES = 3
_RETRY_WAIT = [1, 2]  # seconds before attempt 2, then attempt 3


def idempotency_key(issue: Issue, to: str) -> str:
    return hashlib.sha256(f"{issue.subject}\x00{to}".encode()).hexdigest()


def _is_retryable(status: int) -> bool:
    return status == 429 or status >= 500


def send_one(issue: Issue, to: str) -> dict[str, str]:
    base_url = os.getenv("RESEND_API_URL", "http://localhost:4000")
    api_key = os.getenv("RESEND_API_KEY", "re_practice")

    if urlparse(base_url).hostname != "localhost":
        raise ValueError(f"Refusing to send: {base_url} is not localhost")

    if not any(to.endswith(d) for d in _ALLOWED_DOMAINS):
        raise ValueError(
            f"Refusing to send to {to}: recipient must end with @example.com or @resend.dev"
        )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Idempotency-Key": idempotency_key(issue, to),
    }
    last_exc: ValueError | None = None

    for attempt in range(_MAX_TRIES):
        if attempt > 0:
            time.sleep(_RETRY_WAIT[attempt - 1])
        try:
            with httpx.Client() as client:
                post_resp = client.post(
                    f"{base_url}/emails",
                    headers=headers,
                    json={"from": _FROM, "to": to, "subject": issue.subject, "text": issue.body},
                )
                if post_resp.status_code == 422:
                    raise ValueError(post_resp.json()["message"])
                if _is_retryable(post_resp.status_code):
                    last_exc = ValueError(f"server returned {post_resp.status_code}")
                    continue
                email_id: str = post_resp.json()["id"]
                get_resp = client.get(f"{base_url}/emails/{email_id}", headers=headers)
                if get_resp.status_code == 404:
                    raise ValueError(f"unknown email id: {email_id}")
                if _is_retryable(get_resp.status_code):
                    last_exc = ValueError(f"server returned {get_resp.status_code}")
                    continue
                email_status: str = get_resp.json()["status"]
        except httpx.ConnectError:
            last_exc = ValueError(
                "Practice server is not running. Start it with: npx emulate start --service resend"
            )
            continue
        except httpx.TimeoutException:
            last_exc = ValueError("Request timed out.")
            continue

        return {
            "status_code": str(post_resp.status_code),
            "id": email_id,
            "email_status": email_status,
        }

    raise last_exc or ValueError("Send failed after 3 attempts")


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
            "group": s.group,
            "subject": issue.subject,
            "body": body,
            "run_date": run_date.isoformat(),
        })
    return entries


def send_plan(
    plan: list[dict[str, str]],
    latency: float,
    outbox_path: str = "outbox/sent.json",
) -> tuple[list[dict[str, str]], float]:
    base_url = os.getenv("RESEND_API_URL", "http://localhost:4000")
    api_key = os.getenv("RESEND_API_KEY", "re_practice")

    if urlparse(base_url).hostname != "localhost":
        raise ValueError(f"Refusing to send: {base_url} is not localhost")

    auth = {"Authorization": f"Bearer {api_key}"}
    results: list[dict[str, str]] = []
    start = time.monotonic()

    with httpx.Client() as client:
        for entry in plan:
            time.sleep(latency)
            idem = hashlib.sha256(
                f"{entry['subject']}\x00{entry['to']}".encode()
            ).hexdigest()
            headers = {**auth, "Idempotency-Key": idem}
            last_exc: ValueError | None = None
            for attempt in range(_MAX_TRIES):
                if attempt > 0:
                    time.sleep(_RETRY_WAIT[attempt - 1])
                try:
                    post_resp = client.post(
                        f"{base_url}/emails",
                        headers=headers,
                        json={
                            "from": _FROM,
                            "to": entry["to"],
                            "subject": entry["subject"],
                            "text": entry["body"],
                        },
                    )
                    if post_resp.status_code == 422:
                        raise ValueError(post_resp.json()["message"])
                    if _is_retryable(post_resp.status_code):
                        last_exc = ValueError(f"server returned {post_resp.status_code}")
                        continue
                    email_id: str = post_resp.json()["id"]
                    get_resp = client.get(f"{base_url}/emails/{email_id}", headers=headers)
                    if get_resp.status_code == 404:
                        raise ValueError(f"unknown email id: {email_id}")
                    if _is_retryable(get_resp.status_code):
                        last_exc = ValueError(f"server returned {get_resp.status_code}")
                        continue
                    email_status: str = get_resp.json()["status"]
                    results.append({
                        "to": entry["to"],
                        "group": entry.get("group", ""),
                        "id": email_id,
                        "email_status": email_status,
                    })
                    break
                except httpx.ConnectError:
                    last_exc = ValueError(
                        "Practice server is not running. Start it with: npx emulate start --service resend"
                    )
                    continue
                except httpx.TimeoutException:
                    last_exc = ValueError("Request timed out.")
                    continue
            else:
                raise last_exc or ValueError("Send failed after 3 attempts")

    os.makedirs(os.path.dirname(outbox_path), exist_ok=True)
    with open(outbox_path, "w", encoding="utf-8") as f:
        json.dump(
            [{"id": r["id"], "to": r["to"], "group": r["group"], "status": r["email_status"]} for r in results],
            f,
            indent=2,
        )

    return results, time.monotonic() - start


async def _send_plan_async(
    plan: list[dict[str, str]],
    latency: float,
    limit: int,
    base_url: str,
    headers: dict[str, str],
) -> list[dict[str, str]]:
    sem = asyncio.Semaphore(limit)

    async def send_entry(entry: dict[str, str]) -> dict[str, str]:
        async with sem:
            await asyncio.sleep(latency)
            idem = hashlib.sha256(
                f"{entry['subject']}\x00{entry['to']}".encode()
            ).hexdigest()
            hdrs = {**headers, "Idempotency-Key": idem}
            last_exc: ValueError | None = None
            for attempt in range(_MAX_TRIES):
                if attempt > 0:
                    await asyncio.sleep(_RETRY_WAIT[attempt - 1])
                try:
                    async with httpx.AsyncClient() as client:
                        post_resp = await client.post(
                            f"{base_url}/emails",
                            headers=hdrs,
                            json={
                                "from": _FROM,
                                "to": entry["to"],
                                "subject": entry["subject"],
                                "text": entry["body"],
                            },
                        )
                        if post_resp.status_code == 422:
                            raise ValueError(post_resp.json()["message"])
                        if _is_retryable(post_resp.status_code):
                            last_exc = ValueError(f"server returned {post_resp.status_code}")
                            continue
                        email_id: str = post_resp.json()["id"]
                        get_resp = await client.get(
                            f"{base_url}/emails/{email_id}", headers=hdrs
                        )
                        if get_resp.status_code == 404:
                            raise ValueError(f"unknown email id: {email_id}")
                        if _is_retryable(get_resp.status_code):
                            last_exc = ValueError(f"server returned {get_resp.status_code}")
                            continue
                        email_status: str = get_resp.json()["status"]
                        return {
                            "to": entry["to"],
                            "group": entry.get("group", ""),
                            "id": email_id,
                            "email_status": email_status,
                        }
                except httpx.ConnectError:
                    last_exc = ValueError(
                        "Practice server is not running. Start it with: npx emulate start --service resend"
                    )
                    continue
                except httpx.TimeoutException:
                    last_exc = ValueError("Request timed out.")
                    continue
            raise last_exc or ValueError("Send failed after 3 attempts")

    return list(await asyncio.gather(*[send_entry(e) for e in plan]))


def send_plan_concurrent(
    plan: list[dict[str, str]],
    latency: float,
    limit: int,
    outbox_path: str = "outbox/sent.json",
) -> tuple[list[dict[str, str]], float]:
    base_url = os.getenv("RESEND_API_URL", "http://localhost:4000")
    api_key = os.getenv("RESEND_API_KEY", "re_practice")

    if urlparse(base_url).hostname != "localhost":
        raise ValueError(f"Refusing to send: {base_url} is not localhost")

    headers = {"Authorization": f"Bearer {api_key}"}
    start = time.monotonic()
    results = asyncio.run(_send_plan_async(plan, latency, limit, base_url, headers))

    os.makedirs(os.path.dirname(outbox_path), exist_ok=True)
    with open(outbox_path, "w", encoding="utf-8") as f:
        json.dump(
            [{"id": r["id"], "to": r["to"], "group": r["group"], "status": r["email_status"]} for r in results],
            f,
            indent=2,
        )

    return results, time.monotonic() - start
