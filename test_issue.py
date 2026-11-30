from mailroom.issue import read_issue


def test_issue_01_has_one_link():
    issue = read_issue("issues/issue-01.md")
    assert issue.links == ["https://mezbanpos.com/"]


def test_personalize_puts_name_and_keeps_unsubscribe_url():
    issue = read_issue("issues/issue-01.md")
    result = issue.personalize("Ayesha")
    assert "Ayesha" in result
    assert "{{first_name}}" not in result
    assert "{{unsubscribe_url}}" in result
