from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any


DATE_FMT = "%Y-%m-%d"
DEFAULT_LIMIT_UP_THRESHOLD = 0.098


def _to_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _parse_date(date_value: str) -> datetime:
    return datetime.strptime(date_value, DATE_FMT)


def normalize_records(rows: list[dict[str, Any]], threshold: float = DEFAULT_LIMIT_UP_THRESHOLD) -> list[dict[str, Any]]:
    """Normalize rows and infer is_limit_up when not explicitly provided."""
    normalized: list[dict[str, Any]] = []
    for row in rows:
        close = _to_float(row.get("close"))
        pre_close = _to_float(row.get("pre_close"))
        pct_change = _to_float(row.get("pct_change"))
        if not pct_change and pre_close:
            pct_change = (close - pre_close) / pre_close

        is_limit_up_raw = str(row.get("is_limit_up", "")).strip().lower()
        if is_limit_up_raw in {"1", "true", "yes", "y"}:
            is_limit_up = True
        elif is_limit_up_raw in {"0", "false", "no", "n"}:
            is_limit_up = False
        else:
            is_limit_up = pct_change >= threshold

        normalized.append(
            {
                **row,
                "trade_date": row["trade_date"],
                "code": row["code"],
                "name": row.get("name", ""),
                "close": close,
                "pre_close": pre_close,
                "pct_change": pct_change,
                "is_limit_up": is_limit_up,
            }
        )
    return normalized


def first_limit_up_within_days(records: list[dict[str, Any]], days: int = 10) -> list[dict[str, Any]]:
    """Find first limit-up events where the stock had no limit-up in previous N days."""
    by_code: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rec in records:
        by_code[rec["code"]].append(rec)

    result: list[dict[str, Any]] = []
    window = timedelta(days=days)

    for code_records in by_code.values():
        sorted_records = sorted(code_records, key=lambda r: r["trade_date"])
        recent_limit_up_dates: list[datetime] = []
        for rec in sorted_records:
            trade_date = _parse_date(rec["trade_date"])
            recent_limit_up_dates = [d for d in recent_limit_up_dates if trade_date - d <= window]

            if rec["is_limit_up"] and not recent_limit_up_dates:
                result.append(rec)

            if rec["is_limit_up"]:
                recent_limit_up_dates.append(trade_date)

    return sorted(result, key=lambda r: (r["trade_date"], r["code"]))


def daily_limit_up_statistics(records: list[dict[str, Any]], days_for_first: int = 10) -> list[dict[str, Any]]:
    first_key = {(rec["trade_date"], rec["code"]) for rec in first_limit_up_within_days(records, days=days_for_first)}

    stats: dict[str, dict[str, Any]] = {}
    for rec in records:
        trade_date = rec["trade_date"]
        if trade_date not in stats:
            stats[trade_date] = {
                "trade_date": trade_date,
                "limit_up_count": 0,
                "first_limit_up_count": 0,
            }

        if rec["is_limit_up"]:
            stats[trade_date]["limit_up_count"] += 1
            if (trade_date, rec["code"]) in first_key:
                stats[trade_date]["first_limit_up_count"] += 1

    return [stats[d] for d in sorted(stats)]


def single_stock_sentiment_extremes(records: list[dict[str, Any]], code: str, top_n: int = 3) -> dict[str, list[dict[str, Any]]]:
    stock_records = [dict(r) for r in records if r["code"] == code]
    if not stock_records:
        return {"strong": [], "weak": []}

    for rec in stock_records:
        sentiment_score = rec["pct_change"] + (0.05 if rec["is_limit_up"] else 0.0)
        rec["sentiment_score"] = sentiment_score

    sorted_by_score = sorted(stock_records, key=lambda r: r["sentiment_score"])
    weak = sorted_by_score[:top_n]
    strong = list(reversed(sorted_by_score[-top_n:]))
    return {"strong": strong, "weak": weak}


def read_csv(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return

    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def run(input_path: Path, output_dir: Path, stock_code: str, threshold: float) -> dict[str, Path]:
    rows = read_csv(input_path)
    records = normalize_records(rows, threshold=threshold)

    first_limit_rows = first_limit_up_within_days(records, days=10)
    daily_stats_rows = daily_limit_up_statistics(records, days_for_first=10)
    sentiment = single_stock_sentiment_extremes(records, code=stock_code, top_n=3)

    first_path = output_dir / "first_limit_up_10d.csv"
    stats_path = output_dir / "daily_limit_up_stats.csv"
    strong_path = output_dir / f"{stock_code}_sentiment_strong.csv"
    weak_path = output_dir / f"{stock_code}_sentiment_weak.csv"

    write_csv(first_path, first_limit_rows)
    write_csv(stats_path, daily_stats_rows)
    write_csv(strong_path, sentiment["strong"])
    write_csv(weak_path, sentiment["weak"])

    return {
        "first_limit_up_10d": first_path,
        "daily_limit_up_stats": stats_path,
        "sentiment_strong": strong_path,
        "sentiment_weak": weak_path,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A-share daily limit-up analysis")
    parser.add_argument("--input", required=True, type=Path, help="Input CSV path")
    parser.add_argument("--output-dir", default=Path("output"), type=Path, help="Output directory")
    parser.add_argument("--stock-code", required=True, help="Stock code for sentiment analysis")
    parser.add_argument(
        "--limit-up-threshold",
        default=DEFAULT_LIMIT_UP_THRESHOLD,
        type=float,
        help="Threshold used to infer limit-up when is_limit_up column is absent",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    outputs = run(
        input_path=args.input,
        output_dir=args.output_dir,
        stock_code=args.stock_code,
        threshold=args.limit_up_threshold,
    )
    for name, path in outputs.items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
