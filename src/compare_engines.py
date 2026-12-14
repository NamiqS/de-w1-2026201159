import csv
import time
import tracemalloc
from collections import defaultdict
from pathlib import Path
import duckdb
import pandas as pd

CSV_PATH = Path("data/sales_2026201159.csv")


def run_generator(path: Path) -> dict[tuple[str, str], float]:
    totals = defaultdict(float)
    with path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            val = row["amount"]
            try:
                amt = float(val)
            except ValueError:
                amt = float(val.replace(",", "."))
            totals[(row["category"], row["store"])] += amt
    return dict(totals)


def run_pandas_chunks(path: Path, chunksize: int = 100_000) -> dict[tuple[str, str], float]:
    totals = defaultdict(float)
    reader = pd.read_csv(
        path,
        usecols=["category", "store", "amount"],
        dtype={"category": "string", "store": "string", "amount": "string"},
        chunksize=chunksize,
    )
    for chunk in reader:
        chunk["amount"] = chunk["amount"].str.replace(",", ".", regex=False).astype("float64")
        grouped = chunk.groupby(["category", "store"], sort=False)["amount"].sum()
        for key, val in grouped.items():
            totals[key] += float(val)
    return dict(totals)


def run_duckdb(path: Path) -> dict[tuple[str, str], float]:
    query = f"""
        SELECT
            category,
            store,
            SUM(CAST(REPLACE(amount, ',', '.') AS DOUBLE)) AS total_amount
        FROM read_csv('{path.as_posix()}', types={{'amount': 'VARCHAR'}})
        GROUP BY category, store
    """
    rows = duckdb.sql(query).fetchall()
    return {(cat, store): float(total) for cat, store, total in rows}


def benchmark_engine(name: str, func):
    tracemalloc.start()
    t0 = time.perf_counter()
    result = func()
    elapsed = time.perf_counter() - t0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return name, result, elapsed, peak_bytes / 1024


if __name__ == "__main__":
    engines = [
        ("Python Generator", lambda: run_generator(CSV_PATH)),
        ("Pandas (chunksize=100k)", lambda: run_pandas_chunks(CSV_PATH, 100_000)),
        ("DuckDB SQL", lambda: run_duckdb(CSV_PATH)),
    ]

    results = {}
    print(f"{'Üsul':<25} | {'Müddət (s)':>11} | {'Pik Python RAM (KB)':>20} | {'Ümumi Cəm':>16}")
    print("-" * 80)

    for name, fn in engines:
        _, res, sec, peak_kb = benchmark_engine(name, fn)
        results[name] = res
        print(f"{name:<25} | {sec:>11.4f} | {peak_kb:>20.2f} | {sum(res.values()):>16,.2f}")

    # Nəticələrin eyniliyini yoxlayaq
    base = results["Python Generator"]
    print("\n--- Nəticə Uyğunluğu Yoxlanışı ---")
    for other_name in ["Pandas (chunksize=100k)", "DuckDB SQL"]:
        other = results[other_name]
        max_raw_diff = max(abs(base[k] - other[k]) for k in base)
        rounded_mismatch = [k for k in base if round(base[k], 2) != round(other[k], 2)]
        print(
            f"Generator vs {other_name}: "
            f"2 onluq fərq sayı = {len(rounded_mismatch)}, "
            f"maksimum float64 fərqi = {max_raw_diff:.2e}"
        )

    # DuckDB avtomatik schema təxmini (Maraqlı məsləhət)
    print("\n--- DuckDB Avtomatik DESCRIBE Nəticəsi ---")
    print(duckdb.sql(f"DESCRIBE SELECT * FROM '{CSV_PATH.as_posix()}'"))