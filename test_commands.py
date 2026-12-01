import subprocess


def test_import_bad_rows_exits_zero():
    result = subprocess.run(
        ["uv", "run", "mailroom", "import", "data/new-signups.csv"],
        capture_output=True, text=True
    )
    assert result.returncode == 0


def test_subscribers_missing_explicit_path_exits_2():
    result = subprocess.run(
        ["uv", "run", "mailroom", "subscribers", "--subscribers", "data/no-such-file.csv"],
        capture_output=True, text=True,
    )
    assert result.returncode == 2
    assert "data/no-such-file.csv" in result.stdout
