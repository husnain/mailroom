import http
import json
import os
import sys
from datetime import date
from mailroom.subscribers import read_subscribers, count_total, count_by_group
from mailroom.issue import read_issue
from mailroom.checks import check
from mailroom.send import make_plan, send_one, send_plan, send_plan_concurrent
from mailroom.report import read_sent, summarize


def show_subscribers(path: str) -> None:
    try:
        good, problems = read_subscribers(path)
    except FileNotFoundError:
        print(f"No such file: {path}.")
        sys.exit(2)
    except ValueError as e:
        print(str(e))
        sys.exit(2)
    if problems:
        for p in problems:
            print(f"row {p.row}, {p.field}: {p.message}")
        sys.exit(1)
    groups = count_by_group(good)
    print("Total:", count_total(good))
    for group in groups:
        print(group + ":", groups[group])


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "subscribers":
        sub_path = "data/subscribers.csv"
        if "--subscribers" in sys.argv:
            idx = sys.argv.index("--subscribers")
            sub_path = sys.argv[idx + 1]
        show_subscribers(sub_path)
    elif len(sys.argv) > 2 and sys.argv[1] == "check":
        issue = read_issue(sys.argv[2])
        problems = check(issue)
        if problems:
            for p in problems:
                print(p)
            sys.exit(1)
        else:
            print("OK")
    elif len(sys.argv) > 2 and sys.argv[1] == "import":
        path = sys.argv[2]
        try:
            good, problems = read_subscribers(path, run_date=date.today())
        except FileNotFoundError:
            print(f"No such file: {path}.")
            sys.exit(2)
        except ValueError as e:
            print(str(e))
            sys.exit(2)
        for p in problems:
            print(f"row {p.row}, {p.field}: {p.message}")
        print(f"Imported {len(good)} subscribers.")
    elif sys.argv[1] == "send-one":
        if len(sys.argv) < 5 or "--to" not in sys.argv:
            print("Usage: uv run mailroom send-one <issue> --to <email>")
            sys.exit(2)
        issue_path = sys.argv[2]
        to_idx = sys.argv.index("--to")
        to = sys.argv[to_idx + 1]
        issue = read_issue(issue_path)
        try:
            result = send_one(issue, to)
        except ValueError as e:
            print(str(e))
            sys.exit(1)
        code = int(result["status_code"])
        phrase = http.HTTPStatus(code).phrase
        print(f"{code} {phrase}: {result['id']}")
        print(result["email_status"])
    elif len(sys.argv) >= 3 and sys.argv[1] == "send":
        if "--dry-run" not in sys.argv and "--latency" not in sys.argv:
            print("Usage: uv run mailroom send <issue> --dry-run [--run-date YYYY-MM-DD]")
            print("       uv run mailroom send <issue> --run-date YYYY-MM-DD --latency SECS [--at-once N]")
            sys.exit(2)
        issue_path = sys.argv[2]
        run_date = date.today()
        if "--run-date" in sys.argv:
            idx = sys.argv.index("--run-date")
            run_date = date.fromisoformat(sys.argv[idx + 1])
        issue = read_issue(issue_path)
        problems = check(issue)
        if problems:
            for p in problems:
                print(p)
            sys.exit(1)
        sub_path = "data/subscribers.csv"
        if "--subscribers" in sys.argv:
            idx = sys.argv.index("--subscribers")
            sub_path = sys.argv[idx + 1]
        try:
            good, sub_problems = read_subscribers(sub_path, run_date=run_date)
        except FileNotFoundError:
            print(f"No such file: {sub_path}.")
            sys.exit(2)
        except ValueError as e:
            print(str(e))
            sys.exit(2)
        for p in sub_problems:
            print(f"row {p.row}, {p.field}: {p.message}")
        plan = make_plan(good, issue, run_date)
        if "--dry-run" in sys.argv:
            os.makedirs("outbox", exist_ok=True)
            with open("outbox/plan.json", "w", encoding="utf-8") as f:
                json.dump(plan, f, indent=2)
            print(f"Plan written: {len(plan)} entries.")
        else:
            latency_idx = sys.argv.index("--latency")
            latency = float(sys.argv[latency_idx + 1])
            try:
                if "--at-once" in sys.argv:
                    at_once_idx = sys.argv.index("--at-once")
                    limit = int(sys.argv[at_once_idx + 1])
                    results, elapsed = send_plan_concurrent(plan, latency, limit)
                else:
                    results, elapsed = send_plan(plan, latency)
            except ValueError as e:
                print(str(e))
                sys.exit(1)
            total = len(results)
            for i, r in enumerate(results, 1):
                print(f"{i}/{total}: {r['to']} {r['id']} {r['email_status']}")
            print(f"Done: {total} sent in {elapsed:.1f}s")
    elif len(sys.argv) > 1 and sys.argv[1] == "report":
        sent_path = "outbox/sent.json"
        try:
            records = read_sent(sent_path)
        except FileNotFoundError:
            print(f"No such file: {sent_path}. Run send first.")
            sys.exit(2)
        counts, failures = summarize(records)
        for group, n in counts.items():
            print(f"{group}: {n}")
        if failures:
            print(f"Failures: {len(failures)}")
            for r in failures:
                print(f"  {r['to']} {r['id']} {r['status']}")
        else:
            print("No failures.")
    else:
        print("Usage: uv run mailroom subscribers [--subscribers <file>]")
        print("       uv run mailroom check <issue-file>")
        print("       uv run mailroom import <file>")
        print("       uv run mailroom send <issue> --dry-run [--run-date YYYY-MM-DD] [--subscribers <file>]")
        print("       uv run mailroom send <issue> --run-date YYYY-MM-DD --latency SECS [--at-once N] [--subscribers <file>]")
        print("       uv run mailroom send-one <issue> --to <email>")
        print("       uv run mailroom report")
