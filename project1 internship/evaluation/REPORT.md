# Prototype evaluation

## Scope and method

This prototype's extractor is deterministic and label/regex based; it does not
train a model. Synthetic invoice fixtures have manually verified values and labeled anomaly
types in `ground_truth.csv`. The fixtures exercise date normalization, line
items, duplicate normalization, arithmetic mismatch, missing data, and an
outlier against three same-vendor history records.

The implementation includes PDF text extraction and OCR fallback for
image-only PDF pages and image files. No field-accuracy score is reported for
PDFs or scans until generated fixtures are processed in an environment with
PyMuPDF, Pillow, pytesseract, the Tesseract executable, and independently
verified OCR outputs. Reporting a numeric score without that run would be
misleading.

## Results

| Evaluation slice | Result |
|---|---|
| Text fixture extraction | 56/56 required fields correct (100%) across 8 synthetic invoices; each field scored 8/8. |
| Text-based PDF field accuracy | 56/56 required fields correct (100%) across the same 8 generated PDFs; each field scored 8/8. |
| Scanned-image field accuracy | Not measured: Tesseract is not installed in the current environment. OCR failures are explicitly sent to the review queue. |
| Duplicate detection | Precision 100%, recall 100% (2 TP, 0 FP, 0 FN); both submitted copies are labeled duplicates. |
| Arithmetic checks | Precision 100%, recall 100% (1 TP, 0 FP, 0 FN) on the labeled mismatch; fees/discounts and rounding tolerance also have focused unit tests. |
| High-amount detection | Precision 100%, recall 100% (1 TP, 0 FP, 0 FN) for one labeled outlier and three same-vendor, same-currency peers. |
| Missing-field flags | Precision 100%, recall 100% (1 TP, 0 FP, 0 FN) for the labeled incomplete invoice. |
| Test suite | Run `python -m unittest discover -s tests -v`. |

## Expected failure cases

- Vendor and field labels outside the supported aliases can be missed.
- Ambiguous numeric dates may be interpreted using US month/day ordering before
  day/month ordering; use ISO dates where possible.
- OCR can confuse digits, decimal separators, currency symbols, and labels.
- Amount parsing assumes a period decimal mark and does not infer locale from
  the document.
- Line-item extraction supports simple description / quantity / unit price /
  amount rows, not merged cells, multi-line descriptions, or complex tables.
- Vendor-level history is intentionally unavailable until there are enough
  same-currency records; the threshold can still produce false positives for
  seasonal or one-off purchases.

The scores are on a small synthetic validation set, not a representative
production held-out set. No false positives or misses appeared in these
fixtures, but this small sample does not estimate real-world performance.
Before production use, evaluate on independently
sampled invoices covering more vendors and layouts, review false
positives/negatives by anomaly type, and retain human approval for all
exceptions.
