"""Two apps both send "price". Do they mean the same? Run: python examples/compare_prices.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from contracts.compare_contracts import compare  # noqa: E402

seller = {"field": "price", "definition": "Price of one item", "version": "1", "unit": "each", "currency": "INR"}
buyer = {"field": "price", "definition": "Price of one item", "version": "1", "unit": "per thousand", "currency": "USD"}
result = compare(seller, buyer)
for row in result["parts"]:
    print(f"{row['part']}: {row['result']}. {row['reason']}")
print("\nAdvice:", result["advice"])
