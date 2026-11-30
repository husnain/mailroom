import asyncio
import os
import subprocess
from datetime import date
from typing import Any
from unittest.mock import MagicMock, patch

import httpx
import pytest

from mailroom.issue import Issue, read_issue
from mailroom.send import make_plan, send_one, send_plan_concurrent
from mailroom.subscribers import read_subscribers

subscribers, _ = read_subscribers("data/subscribers.csv")
issue = read_issue("issues/issue-01.md")
RUN_DATE = date(2026, 12, 7)


def test_plan_has_24_entries():
    plan = make_plan(subscribers, issue, RUN_DATE)
    assert len(plan) == 24


def test_first_entry_to_ayesha_with_hi_ayesha():
    plan = make_plan(subscribers, issue, RUN_DATE)
    assert plan[0]["to"] == "ayesha.khan@example.com"
    assert "Hi Ayesha" in plan[0]["body"]


def test_bad_issue_writes_no_plan(tmp_path):
    bad_issue = tmp_path / "bad.md"
    bad_issue.write_text(
        "Subject: MezbanPOS November Update\n"
        "Preview: Manage your restaurant more efficiently with MezbanPOS.\n"
        "\n"
        "No first name here and no footer.\n"
    )
    plan_path = "outbox/plan.json"
    if os.path.exists(plan_path):
        os.remove(plan_path)
    result = subprocess.run(
        [
            "uv", "run", "mailroom", "send", str(bad_issue),
            "--dry-run", "--run-date", "2026-12-07",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert not os.path.exists(plan_path)


def test_send_one_refuses_non_localhost():
    one = Issue(subject="Sub", preview="Pre", body="Body", links=[])
    with patch.dict(os.environ, {"RESEND_API_URL": "http://api.resend.com"}):
        with pytest.raises(ValueError, match="not localhost"):
            send_one(one, "test@example.com")


def test_send_one_refuses_bad_recipient_domain():
    one = Issue(subject="Sub", preview="Pre", body="Body", links=[])
    with pytest.raises(ValueError, match="@example.com or @resend.dev"):
        send_one(one, "test@gmail.com")


def test_send_one_posts_and_reads_back():
    one = Issue(subject="MezbanPOS Update", preview="Pre", body="Hello", links=[])

    post_resp = MagicMock()
    post_resp.status_code = 200
    post_resp.json.return_value = {"id": "test-id-123"}

    get_resp = MagicMock()
    get_resp.json.return_value = {"status": "delivered"}

    with patch("mailroom.send.httpx.Client") as MockClient:
        client = MockClient.return_value.__enter__.return_value
        client.post.return_value = post_resp
        client.get.return_value = get_resp
        result = send_one(one, "test@example.com")

    assert result["status_code"] == "200"
    assert result["id"] == "test-id-123"
    assert result["email_status"] == "delivered"
    client.post.assert_called_once_with(
        "http://localhost:4000/emails",
        headers={"Authorization": "Bearer re_practice"},
        json={
            "from": "onboarding@resend.dev",
            "to": "test@example.com",
            "subject": "MezbanPOS Update",
            "text": "Hello",
        },
    )
    client.get.assert_called_once_with(
        "http://localhost:4000/emails/test-id-123",
        headers={"Authorization": "Bearer re_practice"},
    )


def test_send_one_raises_on_422():
    one = Issue(subject="Sub", preview="Pre", body="Body", links=[])

    post_resp = MagicMock()
    post_resp.status_code = 422
    post_resp.json.return_value = {"message": "Missing required field: subject"}

    with patch("mailroom.send.httpx.Client") as MockClient:
        client = MockClient.return_value.__enter__.return_value
        client.post.return_value = post_resp
        with pytest.raises(ValueError, match="Missing required field: subject"):
            send_one(one, "test@example.com")


def test_send_one_raises_on_404():
    one = Issue(subject="Sub", preview="Pre", body="Body", links=[])

    post_resp = MagicMock()
    post_resp.status_code = 200
    post_resp.json.return_value = {"id": "ghost-id"}

    get_resp = MagicMock()
    get_resp.status_code = 404

    with patch("mailroom.send.httpx.Client") as MockClient:
        client = MockClient.return_value.__enter__.return_value
        client.post.return_value = post_resp
        client.get.return_value = get_resp
        with pytest.raises(ValueError, match="unknown email id: ghost-id"):
            send_one(one, "test@example.com")


def test_send_one_raises_on_connect_error():
    one = Issue(subject="Sub", preview="Pre", body="Body", links=[])

    with patch("mailroom.send.httpx.Client") as MockClient:
        client = MockClient.return_value.__enter__.return_value
        client.post.side_effect = httpx.ConnectError("connection refused")
        with pytest.raises(ValueError, match="Practice server is not running"):
            send_one(one, "test@example.com")


_PLAN_3 = [
    {"to": f"user{i}@example.com", "subject": "Subject", "body": f"body{i}", "run_date": "2026-12-07"}
    for i in range(3)
]

_PLAN_10 = [
    {"to": f"user{i}@example.com", "subject": "Subject", "body": f"body{i}", "run_date": "2026-12-07"}
    for i in range(10)
]


def test_send_plan_concurrent_keeps_order() -> None:
    # user0 is slowest; without gather's ordering, it would appear last in results.
    delays = [0.05, 0.0, 0.02]

    class FakeAsyncClient:
        async def __aenter__(self) -> "FakeAsyncClient":
            return self

        async def __aexit__(self, *args: object) -> None:
            pass

        async def post(self, url: str, **kwargs: Any) -> MagicMock:
            to: str = kwargs["json"]["to"]  # type: ignore[index]
            user_num = int(to[4])
            await asyncio.sleep(delays[user_num])
            resp = MagicMock()
            resp.status_code = 200
            resp.json.return_value = {"id": f"id-user{user_num}"}
            return resp

        async def get(self, url: str, **kwargs: Any) -> MagicMock:
            resp = MagicMock()
            resp.status_code = 200
            resp.json.return_value = {"status": "delivered"}
            return resp

    with patch("mailroom.send.httpx.AsyncClient", FakeAsyncClient):
        results, _ = send_plan_concurrent(_PLAN_3, latency=0.0, limit=3)

    for i in range(3):
        assert results[i]["to"] == _PLAN_3[i]["to"]


def test_send_plan_concurrent_never_exceeds_limit() -> None:
    active = [0]
    max_active = [0]

    class FakeAsyncClient:
        async def __aenter__(self) -> "FakeAsyncClient":
            active[0] += 1
            max_active[0] = max(max_active[0], active[0])
            await asyncio.sleep(0.01)
            return self

        async def __aexit__(self, *args: object) -> None:
            active[0] -= 1

        async def post(self, url: str, **kwargs: Any) -> MagicMock:
            resp = MagicMock()
            resp.status_code = 200
            resp.json.return_value = {"id": "some-id"}
            return resp

        async def get(self, url: str, **kwargs: Any) -> MagicMock:
            resp = MagicMock()
            resp.status_code = 200
            resp.json.return_value = {"status": "delivered"}
            return resp

    with patch("mailroom.send.httpx.AsyncClient", FakeAsyncClient):
        send_plan_concurrent(_PLAN_10, latency=0.0, limit=5)

    assert max_active[0] <= 5
