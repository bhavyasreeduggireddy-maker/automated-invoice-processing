"""Score the labeled synthetic fixtures on text files or generated PDFs."""

import argparse
import csv
from decimal import Decimal
from pathlib import Path

from invoice_processor import FIELDS, extract_invoice, flag_anomalies


ROOT = Path(__file__).resolve().parents[1]
GROUND_TRUTH = Path(__file__).with_name("ground_truth.csv")


def _actual_value(value):
    if isinstance(value, Decimal):
        return format(value, ".2f")
    return value or ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("text", "pdf"), required=True)
    args = parser.parse_args()
    input_dir = ROOT / "samples" / ("text" if args.format == "text" else "documents")

    with GROUND_TRUTH.open(newline="", encoding="utf-8") as source:
        expected = list(csv.DictReader(source))
    records = []
    pairs = []
    for row in expected:
        source_name = Path(row["source_file"])
        document = input_dir / (source_name.name if args.format == "text" else f"{source_name.stem}.pdf")
        if not document.is_file():
            parser.error(f"Missing fixture {document}; generate PDFs with make_sample_inputs.py")
        record = extract_invoice(document)
        records.append(record)
        pairs.append((row, record))
    flag_anomalies(records)

    correct = 0
    field_total = 0
    for expected_row, record in pairs:
        for field in FIELDS:
            field_total += 1
            correct += _actual_value(record[field]) == expected_row[field]
    print(f"{args.format} field accuracy: {correct}/{field_total} ({correct / field_total:.1%})")
    for field in FIELDS:
        field_correct = sum(
            _actual_value(record[field]) == expected_row[field]
            for expected_row, record in pairs
        )
        print(f"  {field}: {field_correct}/{len(pairs)} ({field_correct / len(pairs):.1%})")

    anomaly_types = sorted(
        {
            anomaly
            for row in expected
            for anomaly in row["expected_anomaly_flags"].split(";")
            if anomaly
        }
    )
    for anomaly in anomaly_types:
        true_positive = false_positive = false_negative = 0
        for expected_row, record in pairs:
            expected_flag = anomaly in expected_row["expected_anomaly_flags"].split(";")
            actual_flag = anomaly in record["anomaly_flags"]
            true_positive += expected_flag and actual_flag
            false_positive += not expected_flag and actual_flag
            false_negative += expected_flag and not actual_flag
        precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0
        recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0
        print(
            f"  {anomaly}: precision={precision:.1%}, recall={recall:.1%} "
            f"(TP={true_positive}, FP={false_positive}, FN={false_negative})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
