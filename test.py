import json
import os
import sys
import tempfile
from unittest import mock

import pytest

import main


def create_log_file(entries):
    """Создаёт временный файл с логами и возвращает его путь."""
    fd, path = tempfile.mkstemp(suffix=".log")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        for entry in entries:
            f.write(json.dumps(entry) + "\n")
    return path


def test_register_report():
    @main.register_report("test_report")
    class DummyReport(main.BaseReport):
        def generate(self):
            return "ok"
    assert "test_report" in main.REPORTS
    assert issubclass(main.REPORTS["test_report"], main.BaseReport)


def test_average_report_output():
    logs = [
        {"url": "/a", "response_time": 0.1},
        {"url": "/a", "response_time": 0.3},
        {"url": "/b", "response_time": 0.5},
    ]
    report = main.AverageReport(logs)
    output = report.generate()
    assert "/a" in output
    assert "/b" in output
    assert "0.2" in output
    assert "0.5" in output


@pytest.mark.parametrize("date_str,expected", [
    ("2025-06-22", True),
    ("2025-13-01", False),
    ("2025-06-32", False),
    ("invalid", False),
])
def test_validate_date(date_str, expected):
    assert main.validate_date(date_str) == expected


def test_read_logs_no_file():
    with pytest.raises(FileNotFoundError):
        main.read_logs(["no_such_file.log"])


def test_read_logs_with_date_and_bad_lines(tmp_path, capsys):
    file_path = tmp_path / "logs.log"
    valid_entry = {"@timestamp": "2025-06-22T12:00:00", "url": "/a", "response_time": 0.1}
    invalid_json = "{not a json}"
    other_date_entry = {"@timestamp": "2025-06-21T12:00:00", "url": "/b", "response_time": 0.2}

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(json.dumps(valid_entry) + "\n")
        f.write(invalid_json + "\n")
        f.write(json.dumps(other_date_entry) + "\n")

    logs = main.read_logs([str(file_path)], date_filter="2025-06-22")
    captured = capsys.readouterr()

    assert len(logs) == 1
    assert logs[0]["url"] == "/a"
    assert "[Warning]" in captured.out


def test_read_logs_without_date(tmp_path):
    file_path = tmp_path / "logs.log"
    entry1 = {"@timestamp": "2025-06-22T12:00:00", "url": "/a", "response_time": 0.1}
    entry2 = {"@timestamp": "2025-06-23T12:00:00", "url": "/b", "response_time": 0.2}
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(json.dumps(entry1) + "\n")
        f.write(json.dumps(entry2) + "\n")

    logs = main.read_logs([str(file_path)])
    assert len(logs) == 2


def test_main_success(monkeypatch, capsys):
    file_path = create_log_file([
        {"url": "/a", "response_time": 0.1}
    ])

    monkeypatch.setattr(sys, "argv", ["main.py", "--file", file_path, "--report", "average"])
    main.main()
    captured = capsys.readouterr()
    assert "/a" in captured.out


def test_main_unknown_report(monkeypatch):
    file_path = create_log_file([
        {"url": "/a", "response_time": 0.1}
    ])

    monkeypatch.setattr(sys, "argv", ["main.py", "--file", file_path, "--report", "unknown"])
    with pytest.raises(ValueError) as exc:
        main.main()
    assert "Unknown report" in str(exc.value)


def test_main_wrong_date_format(monkeypatch):
    file_path = create_log_file([
        {"url": "/a", "response_time": 0.1}
    ])
    monkeypatch.setattr(sys, "argv", ["main.py", "--file", file_path, "--report", "average", "--date", "bad-date"])
    with pytest.raises(ValueError) as exc:
        main.main()
    assert "Wrong date format" in str(exc.value)


def test_main_no_logs(monkeypatch, tmp_path):
    file_path = tmp_path / "empty.log"
    file_path.write_text("", encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["main.py", "--file", str(file_path), "--report", "average"])
    with pytest.raises(SystemExit) as exc:
        main.main()
    assert exc.value.code == 0


def test_main_exception_handling(monkeypatch):
    def bad_generate(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(main.AverageReport, "generate", bad_generate)
    file_path = create_log_file([{"url": "/a", "response_time": 0.1}])
    monkeypatch.setattr(sys, "argv", ["main.py", "--file", file_path, "--report", "average"])
    with pytest.raises(SystemExit) as exc:
        with mock.patch("builtins.print"):
            main.__name__ == "__main__"
            try:
                main.main()
            except Exception as e:
                print(f"[Error] {e}", file=sys.stderr)
                sys.exit(1)
    assert exc.type == SystemExit
