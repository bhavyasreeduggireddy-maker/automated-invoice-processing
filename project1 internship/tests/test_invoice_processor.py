import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from invoice_processor import extract_invoice, flag_anomalies, process_directory


class InvoiceProcessorTests(unittest.TestCase):
    def test_extracts_and_normalizes_labeled_invoice(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.txt"
            path.write_text(
                "Vendor Name: Northwind Supplies\n"
                "Invoice Number: NW-104\n"
                "Invoice Date: January 5, 2025\n"
                "Currency: USD\n"
                "Subtotal: $100.00\nTax: $8.25\nTotal Due: $108.25\n"
                "Paper 2 10.00 20.00\n",
                encoding="utf-8",
            )
            record = extract_invoice(path)

        self.assertEqual(record["invoice_date"], "2025-01-05")
        self.assertEqual(record["subtotal"], Decimal("100.00"))
        self.assertEqual(record["currency"], "USD")
        self.assertEqual(record["line_items"][0]["description"], "Paper")
        self.assertEqual(record["flagged_fields"], [])

    def test_discount_and_fees_are_included_in_arithmetic_check(self):
        records = [
            {
                "source_file": "valid.txt",
                "vendor_name": "Acme",
                "invoice_number": "A1",
                "currency": "USD",
                "subtotal": Decimal("100"),
                "tax": Decimal("10"),
                "discount": Decimal("5"),
                "fees": Decimal("2"),
                "total": Decimal("107"),
                "flagged_fields": [],
                "anomaly_flags": [],
                "reasons": [],
            }
        ]
        flag_anomalies(records)
        self.assertNotIn("arithmetic_mismatch", records[0]["anomaly_flags"])

    def test_duplicate_and_arithmetic_mismatch_are_flagged(self):
        base = {
            "vendor_name": "Acme, Inc.",
            "currency": "USD",
            "subtotal": Decimal("100"),
            "tax": Decimal("10"),
            "discount": None,
            "fees": None,
            "total": Decimal("125"),
            "flagged_fields": [],
            "anomaly_flags": [],
            "reasons": [],
        }
        records = [
            dict(base, source_file="one.txt", invoice_number="INV-1"),
            dict(base, source_file="two.txt", invoice_number="inv 1"),
        ]
        flag_anomalies(records)

        self.assertIn("duplicate", records[0]["anomaly_flags"])
        self.assertIn("duplicate", records[1]["anomaly_flags"])
        self.assertIn("arithmetic_mismatch", records[0]["anomaly_flags"])

    def test_high_amount_uses_other_same_vendor_currency_records(self):
        amounts = [Decimal("100"), Decimal("110"), Decimal("90"), Decimal("500")]
        records = []
        for index, total in enumerate(amounts):
            records.append(
                {
                    "source_file": f"{index}.txt",
                    "vendor_name": "Acme",
                    "invoice_number": str(index),
                    "currency": "USD",
                    "subtotal": None,
                    "tax": None,
                    "discount": None,
                    "fees": None,
                    "total": total,
                    "flagged_fields": [],
                    "anomaly_flags": [],
                    "reasons": [],
                }
            )
        flag_anomalies(records)
        self.assertIn("unusually_high", records[-1]["anomaly_flags"])
        self.assertNotIn("unusually_high", records[0]["anomaly_flags"])

    def test_writes_records_and_review_queue(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inputs = root / "invoices"
            inputs.mkdir()
            (inputs / "incomplete.txt").write_text("Vendor: Acme\n", encoding="utf-8")
            records_path, review_path = process_directory(inputs, root / "out")

            self.assertTrue(records_path.is_file())
            self.assertTrue(review_path.is_file())
            review_text = review_path.read_text(encoding="utf-8")
            self.assertIn("invoice_number", review_text)
            self.assertIn("missing_fields", review_text)


if __name__ == "__main__":
    unittest.main()
