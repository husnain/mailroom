from mailroom.checks import check
from mailroom.issue import Issue, read_issue

VALID = Issue(
    subject="MezbanPOS November Update",
    preview="Manage your restaurant more efficiently with MezbanPOS.",
    body=(
        "\n"
        "Hi {{first_name}},\n"
        "\n"
        "This month we improved table management and reporting.\n"
        "\n"
        "[See What's New](https://mezbanpos.com/)\n"
        "\n"
        "Take care,\n"
        "The MezbanPOS Team\n"
        "\n"
        "You're getting this because you signed up for MezbanPOS updates.\n"
        "Unsubscribe: {{unsubscribe_url}}\n"
    ),
    links=["https://mezbanpos.com/"],
)


def test_valid_issue_has_no_problems():
    issue = read_issue("issues/issue-01.md")
    assert check(issue) == []


def test_preview_91_chars_has_one_problem():
    issue = Issue(
        subject=VALID.subject,
        preview="x" * 82,
        body=VALID.body,
        links=VALID.links,
    )
    assert len(check(issue)) == 1


def test_no_first_name_has_one_problem():
    issue = Issue(
        subject=VALID.subject,
        preview=VALID.preview,
        body=VALID.body.replace("{{first_name}}", "Friend"),
        links=VALID.links,
    )
    assert len(check(issue)) == 1


def test_two_links_has_one_problem():
    issue = Issue(
        subject=VALID.subject,
        preview=VALID.preview,
        body=VALID.body,
        links=["https://mezbanpos.com/", "http://mezbanpos.com"],
    )
    assert len(check(issue)) == 1


def test_preview_repeating_subject_has_one_problem():
    issue = Issue(
        subject=VALID.subject,
        preview=VALID.subject,
        body=VALID.body,
        links=VALID.links,
    )
    assert len(check(issue)) == 1


def test_no_footer_and_no_greeting_has_two_problems():
    issue = Issue(
        subject=VALID.subject,
        preview=VALID.preview,
        body=VALID.body.replace("{{first_name}}", "Friend").replace(
            "You're getting this because you signed up for MezbanPOS updates.\n"
            "Unsubscribe: {{unsubscribe_url}}\n",
            "",
        ),
        links=VALID.links,
    )
    assert len(check(issue)) == 2
