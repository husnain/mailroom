from mailroom.issue import Issue


def check(issue: Issue) -> list[str]:
    problems = []

    if len("Subject: " + issue.subject) > 50:
        problems.append("Subject: line is too long (over 50 characters)")

    if len("Preview: " + issue.preview) > 90:
        problems.append("Preview: line is too long (over 90 characters)")

    if issue.preview == issue.subject:
        problems.append("Preview must not repeat the subject")

    if "{{first_name}}" not in issue.body:
        problems.append("{{first_name}} is missing from the body")

    if len(issue.links) != 1:
        problems.append(f"Must have exactly one link, found {len(issue.links)}")

    body_lines = issue.body.splitlines()
    has_getting = any(line.startswith("You're getting this because") for line in body_lines)
    has_unsub = any("Unsubscribe: {{unsubscribe_url}}" in line for line in body_lines)
    if not (has_getting and has_unsub):
        problems.append("Footer is missing")

    return problems
