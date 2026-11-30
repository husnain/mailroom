import re
from dataclasses import dataclass


@dataclass
class Issue:
    subject: str
    preview: str
    body: str
    links: list[str]

    def personalize(self, first_name: str) -> str:
        return self.body.replace("{{first_name}}", first_name)


def read_issue(path: str) -> Issue:
    text = open(path, encoding="utf-8").read()
    lines = text.splitlines()
    subject = lines[0].removeprefix("Subject: ")
    preview = lines[1].removeprefix("Preview: ")
    body = "\n".join(lines[2:])
    links = re.findall(r"https?://[^\s)]+", body)
    return Issue(subject=subject, preview=preview, body=body, links=links)
