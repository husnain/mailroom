import json


def read_sent(path: str) -> list[dict[str, str]]:
    with open(path, encoding="utf-8") as f:
        data: list[dict[str, str]] = json.load(f)
        return data


def summarize(records: list[dict[str, str]]) -> tuple[dict[str, int], list[dict[str, str]]]:
    counts: dict[str, int] = {}
    failures: list[dict[str, str]] = []
    for r in records:
        if r["status"] in ("sent", "delivered"):
            group = r["group"]
            counts[group] = counts.get(group, 0) + 1
        else:
            failures.append(r)
    return counts, failures
