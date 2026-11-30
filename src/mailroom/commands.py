import sys
from datetime import date
from mailroom.subscribers import read_subscribers, count_total, count_by_group
from mailroom.issue import read_issue
from mailroom.checks import check


def show_subscribers() -> None:
    path = "data/subscribers.csv"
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
        show_subscribers()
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
    else:
        print("Usage: uv run mailroom subscribers")
        print("       uv run mailroom check <issue-file>")
        print("       uv run mailroom import <file>")
