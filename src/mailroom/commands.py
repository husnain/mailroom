import sys
from mailroom.subscribers import read_subscribers, count_total, count_by_group
from mailroom.issue import read_issue
from mailroom.checks import check


def show_subscribers():
    rows = read_subscribers("data/subscribers.csv")
    groups = count_by_group(rows)
    print("Total:", count_total(rows))
    for group in groups:
        print(group + ":", groups[group])


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "subscribers":
        show_subscribers()
    elif len(sys.argv) > 2 and sys.argv[1] == "check":
        text = read_issue(sys.argv[2])
        problems = check(text)
        if problems:
            for p in problems:
                print(p)
            sys.exit(1)
        else:
            print("OK")
    else:
        print("Usage: uv run mailroom subscribers")
        print("       uv run mailroom check <issue-file>")
