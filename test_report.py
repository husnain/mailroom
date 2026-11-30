from datetime import date
from unittest.mock import MagicMock, patch

from mailroom.issue import read_issue
from mailroom.send import make_plan, send_plan
from mailroom.subscribers import read_subscribers

subscribers, _ = read_subscribers("data/subscribers.csv")
issue = read_issue("issues/issue-01.md")
RUN_DATE = date(2026, 12, 7)


def test_report_8_per_group_no_failures(tmp_path):
    plan = make_plan(subscribers, issue, RUN_DATE)
    sent_path = str(tmp_path / "sent.json")

    counter = [0]

    def fake_post(*args, **kwargs):
        counter[0] += 1
        r = MagicMock()
        r.status_code = 200
        r.json.return_value = {"id": f"id-{counter[0]}"}
        return r

    def fake_get(*args, **kwargs):
        r = MagicMock()
        r.status_code = 200
        r.json.return_value = {"status": "delivered"}
        return r

    with patch("mailroom.send.httpx.Client") as MockClient:
        client = MockClient.return_value.__enter__.return_value
        client.post.side_effect = fake_post
        client.get.side_effect = fake_get
        with patch("mailroom.send.time.sleep"):
            send_plan(plan, latency=0.0, outbox_path=sent_path)

    from mailroom.report import read_sent, summarize

    records = read_sent(sent_path)
    counts, failures = summarize(records)

    assert counts["tea-curious"] == 8
    assert counts["gift-buyers"] == 8
    assert counts["daily-drinkers"] == 8
    assert failures == []
