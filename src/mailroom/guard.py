import json
import sys
from typing import Any

_ALLOWED_DOMAINS = ("@example.com", "@resend.dev")
_GUARDED_TOOLS = ("send-email", "send-batch-emails")


def _check_address(addr: str) -> str | None:
    if not any(addr.endswith(d) for d in _ALLOWED_DOMAINS):
        return f"recipient {addr}: must end with @example.com or @resend.dev"
    return None


def guard(data: Any) -> list[str]:
    tool_name: str = data.get("tool_name", "")
    if tool_name not in _GUARDED_TOOLS:
        return []
    tool_input: dict[str, Any] = data.get("tool_input") or {}
    failures: list[str] = []
    for field in ("to", "cc", "bcc"):
        value: Any = tool_input.get(field)
        if value is None:
            continue
        addrs: list[str] = [value] if isinstance(value, str) else list(value)
        for addr in addrs:
            msg = _check_address(addr)
            if msg:
                failures.append(msg)
    return failures


def main() -> None:
    data: Any = json.load(sys.stdin)
    failures = guard(data)
    if failures:
        for f in failures:
            print(f, file=sys.stderr)
        sys.exit(2)
