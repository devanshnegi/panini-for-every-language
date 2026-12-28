"""Check a spreadsheet of translations with the existing language checks.

Usage:
    python -m langrules.batch INPUT.csv OUTPUT.csv --from eng --to hin

Input columns: source, translated. Every other column is kept, in the same order.
New columns: needs_review, parts_to_review, reasons, could_not_judge.

A clean result (needs_review = no) means the checks found nothing missing.
It does not prove that the translation is right.
"""
import argparse
import csv
import sys
from pathlib import Path

from .checks import check

NEW_COLUMNS = ("needs_review", "parts_to_review", "reasons", "could_not_judge")


csv.field_size_limit(10_000_000)


def guard(value):
    """Prefix text that a spreadsheet could treat as a formula with an apostrophe."""
    if value and value[0] in "=+-@":
        return "'" + value
    return value


def _fail(message):
    print(f"ERROR: {message}", file=sys.stderr)
    return 2


def _row_check(source, translated, source_language, target_language):
    """Return the four new cell values for one row."""
    if not source.strip() or not translated.strip():
        return "yes", "", "Empty cell", ""
    result = check(source, translated, source_language, target_language)
    review_parts, review_reasons, unknown_parts = [], [], []
    for item in result["checks"]:
        if item["result"] == "review":
            review_parts.append(item["part"])
            review_reasons.append(f"{item['part']}: {item['why']}")
        elif item["result"] == "cannot judge":
            unknown_parts.append(item["part"])
    needs = "yes" if result["needs_review"] else "no"
    return (
        needs,
        guard("; ".join(review_parts)),
        guard("; ".join(review_reasons)),
        guard("; ".join(unknown_parts)),
    )


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="python -m langrules.batch",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("input", help="input CSV file (UTF-8, with or without BOM)")
    p.add_argument("output", help="output CSV file (UTF-8 with BOM)")
    p.add_argument("--from", dest="source_language", default="", metavar="CODE",
                   help="three-letter language code of the source column, such as eng")
    p.add_argument("--to", dest="target_language", default="", metavar="CODE",
                   help="three-letter language code of the translated column, such as hin")
    args = p.parse_args(argv)

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        return _fail(f"input file not found: {input_path}")
    if input_path.resolve() == output_path.resolve():
        return _fail("input and output must be different files")

    try:
        f_in = open(input_path, encoding="utf-8-sig", newline="")
    except OSError as e:
        return _fail(f"could not open input: {e}")

    with f_in:
        reader = csv.DictReader(f_in)
        fieldnames = reader.fieldnames
        if not fieldnames:
            return _fail("input has no header row")
        missing = [c for c in ("source", "translated") if c not in fieldnames]
        if missing:
            return _fail(f"missing columns in input: {', '.join(missing)}")

        taken = [c for c in NEW_COLUMNS if c in fieldnames]
        if taken:
            return _fail(f"input already has columns named: {', '.join(taken)}. Rename them first.")

        out_fields = list(fieldnames) + list(NEW_COLUMNS)

        try:
            f_out = open(output_path, "w", encoding="utf-8-sig", newline="")
        except OSError as e:
            return _fail(f"could not open output: {e}")

        with f_out:
            writer = csv.DictWriter(f_out, fieldnames=out_fields, extrasaction="ignore")
            writer.writeheader()

            total = reviewed = 0
            per_part = {}

            for row in reader:
                total += 1
                source = row.get("source") or ""
                translated = row.get("translated") or ""
                needs, parts, reasons, unknown = _row_check(
                    source, translated, args.source_language, args.target_language)
                out = {k: (row.get(k) or "") for k in fieldnames}
                out.update(
                    needs_review=needs,
                    parts_to_review=parts,
                    reasons=reasons,
                    could_not_judge=unknown,
                )
                writer.writerow(out)
                if needs == "yes":
                    reviewed += 1
                for part in parts.split("; "):
                    if part:
                        per_part[part] = per_part.get(part, 0) + 1

    print(f"rows: {total}")
    print(f"rows to review: {reviewed}")
    for part in sorted(per_part):
        print(f"  {part}: {per_part[part]}")
    return 0


def run(argv=None):
    try:
        return main(argv)
    except UnicodeDecodeError:
        return _fail("the input is not UTF-8. In Excel, save it as: CSV UTF-8 (Comma delimited)")


if __name__ == "__main__":
    sys.exit(run())
