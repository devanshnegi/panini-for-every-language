"""Did the numbers, dates and "not" survive? Run: python examples/check_translation.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from langrules.checks import check  # noqa: E402

source = "Do not pay more than 1,200 euros before 28/12/2026."
for translation in ("Zahlen Sie vor dem 28.12.2026 nicht mehr als 1.200 Euro.", "Zahlen Sie vor dem 28.12.2026 mehr als 12.000 Euro."):
    print("\n" + translation)
    for row in check(source, translation, "eng", "deu")["checks"]:
        print(f"  {row['part']}: {row['result']}. {row['why']}")
