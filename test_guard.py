import json
import subprocess


def _run(data: dict) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["uv", "run", "mailroom-guard"],
        input=json.dumps(data),
        capture_output=True,
        text=True,
    )


def test_gmail_recipient_exits_2_with_reason():
    result = _run({"tool_name": "send-email", "tool_input": {"to": "sara.ali@gmail.com"}})
    assert result.returncode == 2
    assert result.stderr != ""


def test_resend_recipient_exits_0():
    result = _run({"tool_name": "send-email", "tool_input": {"to": "delivered@resend.dev"}})
    assert result.returncode == 0


def test_other_tool_exits_0():
    result = _run({"tool_name": "read-file", "tool_input": {"path": "/etc/passwd"}})
    assert result.returncode == 0
