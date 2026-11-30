import subprocess


def test_import_bad_rows_exits_zero():
    result = subprocess.run(
        ["uv", "run", "mailroom", "import", "data/new-signups.csv"],
        capture_output=True, text=True
    )
    assert result.returncode == 0
