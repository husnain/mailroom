import pathlib
from mailroom.checks import check

VALID = (
    "Subject: MezbanPOS November Update\n"
    "Preview: Manage your restaurant more efficiently with MezbanPOS.\n"
    "\n"
    "Hi {{first_name}},\n"
    "\n"
    "This month we improved table management and reporting.\n"
    "\n"
    "[See What's New](https://mezbanpos.com/updates)\n"
    "\n"
    "Take care,\n"
    "The MezbanPOS Team\n"
    "\n"
    "You're getting this because you signed up for MezbanPOS updates.\n"
    "Unsubscribe: {{unsubscribe_url}}\n"
)


def test_valid_issue_has_no_problems():
    text = pathlib.Path("issues/issue-01.md").read_text(encoding="utf-8")
    assert check(text) == []


def test_preview_91_chars_has_one_problem():
    long_line = "Preview: " + "x" * 82  # 9 + 82 = 91 characters
    text = VALID.replace(
        "Preview: Manage your restaurant more efficiently with MezbanPOS.",
        long_line,
    )
    assert len(check(text)) == 1


def test_no_first_name_has_one_problem():
    text = VALID.replace("{{first_name}}", "Friend")
    assert len(check(text)) == 1


def test_two_links_has_one_problem():
    text = VALID.replace(
        "[See What's New](https://mezbanpos.com/updates)\n",
        "[See What's New](https://mezbanpos.com/updates)\n"
        "[Old Site](http://mezbanpos.com)\n",
    )
    assert len(check(text)) == 1


def test_no_footer_and_no_greeting_has_two_problems():
    text = VALID.replace("{{first_name}}", "Friend").replace(
        "You're getting this because you signed up for MezbanPOS updates.\n"
        "Unsubscribe: {{unsubscribe_url}}\n",
        "",
    )
    assert len(check(text)) == 2
