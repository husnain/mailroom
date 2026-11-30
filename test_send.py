import os
import subprocess
from datetime import date
from unittest.mock import MagicMock, patch

import httpx
import pytest

from mailroom.issue import Issue, read_issue
from mailroom.send import make_plan, send_one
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
