from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, ValidationError, field_validator

_COLUMNS = ["first_name", "last_name", "email", "group", "joined_on", "consent"]


class Subscriber(BaseModel):
    first_name: str
    last_name: str
    email: str
    group: Literal["tea-curious", "gift-buyers", "daily-drinkers"]
    joined_on: date
    consent: str

    @field_validator("email")
    @classmethod
    def email_not_empty(cls, v: str) -> str:
        if not v:
            raise ValueError("email is required")
        if not v.endswith("@example.com"):
            raise ValueError("email must end with @example.com")
        return v

    @field_validator("consent")
    @classmethod
    def consent_not_empty(cls, v: str) -> str:
        if not v:
            raise ValueError("consent is required")
        return v


@dataclass
class Problem:
    row: int
    field: str
    message: str


def read_subscribers(path: str, run_date: date | None = None) -> tuple[list[Subscriber], list[Problem]]:
    text = open(path, encoding="utf-8").read()
    lines = text.splitlines()
    header = lines[0].split(",")
    if header != _COLUMNS:
        raise ValueError(f"Wrong columns in {path}. Expected: {', '.join(_COLUMNS)}.")
    good: list[Subscriber] = []
    problems: list[Problem] = []
    for i, line in enumerate(lines[1:], start=2):
        if line.strip() == "":
            continue
        parts = line.split(",")
        try:
            s = Subscriber.model_validate({
                "first_name": parts[0],
                "last_name": parts[1],
                "email": parts[2],
                "group": parts[3],
                "joined_on": parts[4],
                "consent": parts[5],
            })
            if run_date is not None and s.joined_on > run_date:
                problems.append(Problem(row=i, field="joined_on", message="joined_on is after run date"))
            else:
                good.append(s)
        except ValidationError as e:
            for err in e.errors():
                field = str(err["loc"][0])
                msg = err["msg"]
                if msg.startswith("Value error, "):
                    msg = msg[len("Value error, "):]
                problems.append(Problem(row=i, field=field, message=msg))
    return good, problems


def count_total(subscribers: list[Subscriber]) -> int:
    return len(subscribers)


def joined_last_30_days(subscribers: list[Subscriber], run_date: date) -> list[Subscriber]:
    cutoff = run_date - timedelta(days=30)
    return [s for s in subscribers if s.joined_on >= cutoff]


def count_by_group(subscribers: list[Subscriber]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for s in subscribers:
        if s.group in counts:
            counts[s.group] = counts[s.group] + 1
        else:
            counts[s.group] = 1
    return counts
