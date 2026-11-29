import re


def check(text):
    problems = []
    lines = text.splitlines()

    if not lines or not lines[0].startswith("Subject: "):
        problems.append("Subject: line is missing")
    elif len(lines[0]) > 50:
        problems.append("Subject: line is too long (over 50 characters)")

    if len(lines) < 2 or not lines[1].startswith("Preview: "):
        problems.append("Preview: line is missing")
    elif len(lines[1]) > 90:
        problems.append("Preview: line is too long (over 90 characters)")

    if "{{first_name}}" not in text:
        problems.append("{{first_name}} is missing from the body")

    links = re.findall(r'\[.+?\]\(https?://[^)]+\)', text)
    if len(links) != 1:
        problems.append(f"Must have exactly one link, found {len(links)}")

    has_getting = any(line.startswith("You're getting this because") for line in lines)
    has_unsub = any("Unsubscribe: {{unsubscribe_url}}" in line for line in lines)
    if not (has_getting and has_unsub):
        problems.append("Footer is missing")

    return problems
