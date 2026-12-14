import csv
import time
import tracemalloc
from collections import defaultdict
from pathlib import Path

DATA_PATH = Path("data/sales_2026201159.csv")


def stream_sales(filepath: Path):
    """CSV faylını yaddaşa tam yükləmədən sətir-sətir oxuyan generator."""
    with filepath.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            yield row


def aggregate_sales(filepath: Path):
    totals = defaultdict(float)
    total_rows = 0
    malformed_rows = 0
    malformed_amount_sum = 0.0

    for row in stream_sales(filepath):
        total_rows += 1
        raw_amount = row["amount"]

        try:
            amount = float(raw_amount)
        except ValueError:
            # Onluq nöqtə əvəzinə vergül istifadə olunan sətirlərin düzəldilməsi
            malformed_rows += 1
            amount = float(raw_amount.replace(",", "."))
            malformed_amount_sum += amount

        key = (row["category"], row["store"])
        totals[key] += amount

    return totals, total_rows, malformed_rows, malformed_amount_sum


if __name__ == "__main__":
    tracemalloc.start()
    t0 = time.perf_counter()

    totals, total_rows, malformed_rows, malformed_sum = aggregate_sales(DATA_PATH)

    elapsed = time.perf_counter() - t0
    current_mem, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    grand_total = sum(totals.values())

    print(f"Emal olunan sətir sayı: {total_rows:,}")
    print(f"Birbaşa float()-a çevrilməyən sətirlər: {malformed_rows:,} ({malformed_rows / total_rows * 100:.3f}%)")
    print(f"Düzəldilən sətirlərin cəmi: {malformed_sum:,.2f}")
    print(f"Ümumi məbləğ (bütün sətirlər): {grand_total:,.2f}")
    print(f"İcra müddəti: {elapsed:.3f} san")
    print(f"Pik yaddaş (tracemalloc): {peak_mem / 1024:.2f} KB ({peak_mem / (1024 * 1024):.4f} MB)\n")

    print(f"{'Kateqoriya':<15} | {'Mağaza':<18} | {'Ümumi Məbləğ':>15}")
    print("-" * 54)
    for (cat, store), total in sorted(totals.items()):
        print(f"{cat:<15} | {store:<18} | {total:>15,.2f}")