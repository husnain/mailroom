from datetime import date
from mailroom.subscribers import read_subscribers, count_total, count_by_group, joined_last_30_days, Problem

subscribers, _ = read_subscribers("data/subscribers.csv")

RUN_DATE = date(2026, 12, 1)


def test_total_subscriber_count_is_24():
    assert count_total(subscribers) == 24


def test_there_are_3_groups():
    assert len(count_by_group(subscribers)) == 3


def test_tea_curious_has_8_subscribers():
    assert count_by_group(subscribers)["tea-curious"] == 8


def test_gift_buyers_has_8_subscribers():
    assert count_by_group(subscribers)["gift-buyers"] == 8


def test_daily_drinkers_has_8_subscribers():
    assert count_by_group(subscribers)["daily-drinkers"] == 8


def test_joined_last_30_days_with_run_date_2026_11_20():
    assert joined_last_30_days(subscribers, date(2026, 11, 20)) == ...


def test_new_signups_gives_2_good_subscribers():
    good, _ = read_subscribers("data/new-signups.csv", run_date=RUN_DATE)
    assert len(good) == 2


def test_new_signups_gives_6_problems():
    _, problems = read_subscribers("data/new-signups.csv", run_date=RUN_DATE)
    assert len(problems) == 6


def test_new_signups_problems_have_row_numbers():
    _, problems = read_subscribers("data/new-signups.csv", run_date=RUN_DATE)
    assert [p.row for p in problems] == [3, 4, 5, 6, 7, 8]


def test_new_signups_problems_have_field_names():
    _, problems = read_subscribers("data/new-signups.csv", run_date=RUN_DATE)
    assert [p.field for p in problems] == ["email", "consent", "group", "joined_on", "email", "joined_on"]


def test_row_with_two_bad_fields_gives_two_problems():
    _, problems = read_subscribers("data/two-errors.csv")
    assert len(problems) == 2
