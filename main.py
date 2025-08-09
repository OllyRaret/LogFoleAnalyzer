import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import datetime

from tabulate import tabulate

REPORTS = {}


def register_report(name):
    def decorator(cls):
        REPORTS[name] = cls
        return cls
    return decorator


class BaseReport:
    def __init__(self, logs):
        self.logs = logs

    def generate(self):
        raise NotImplementedError


@register_report("average")
class AverageReport(BaseReport):
    def generate(self):
        stats = defaultdict(lambda: {"count": 0, "total_time": 0.0})
        for log in self.logs:
            url = log.get("url")
            rt = log.get("response_time", 0.0)
            stats[url]["count"] += 1
            stats[url]["total_time"] += rt

        table = []
        for url, data in stats.items():
            avg_time = data["total_time"] / data["count"]
            table.append([url, data["count"], round(avg_time, 3)])

        return tabulate(
            table,
            headers=["Endpoint", "Requests", "Avg Response Time"],
            tablefmt="pretty"
        )


def validate_date(date_str):
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def read_logs(files, date_filter=None):
    logs = []
    for file_path in files:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, start=1):
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    print(f"[Warning] Incorrect line {line_num} in file {file_path}")
                    continue

                if date_filter:
                    log_date = entry.get("@timestamp", "").split("T")[0]
                    if log_date != date_filter:
                        continue
                logs.append(entry)
    return logs


def main():
    parser = argparse.ArgumentParser(description="Log file analyzer")
    parser.add_argument("--file", nargs="+", required=True, help="Path to log file(s)")
    parser.add_argument("--report", required=True, help="Report type (e.g., average)")
    parser.add_argument("--date", help="Filter by date (YYYY-MM-DD)")

    args = parser.parse_args()

    if args.report not in REPORTS:
        raise ValueError(f"Unknown report: {args.report}. Allowed: {', '.join(REPORTS.keys())}")

    if args.date and not validate_date(args.date):
        raise ValueError(f"Wrong date format: {args.date}. Use YYYY-MM-DD")

    logs = read_logs(args.file, args.date)

    if not logs:
        print("No logs found")
        sys.exit(0)

    report_class = REPORTS[args.report]
    report = report_class(logs)
    print(report.generate())


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[Error] {e}", file=sys.stderr)
        sys.exit(1)
