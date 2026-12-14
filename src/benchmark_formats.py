import json
import time
from pathlib import Path
import pandas as pd
import pyarrow as pa
import pyarrow.json as pa_json
import pyarrow.parquet as pq

CSV_PATH = Path("data/sales_2026201159.csv")
JSONL_PATH = Path("data/sales_2026201159.jsonl")
PARQUET_SNAPPY_PATH = Path("data/sales_2026201159_snappy.parquet")
PARQUET_ZSTD_PATH = Path("data/sales_2026201159_zstd.parquet")
RUNS = 3


def avg_time(func, runs: int = RUNS) -> float:
    durations = []
    for _ in range(runs):
        t0 = time.perf_counter()
        func()
        durations.append(time.perf_counter() - t0)
    return sum(durations) / len(durations)


def load_clean_dataframe(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(
        csv_path,
        dtype={
            "id": "int64",
            "category": "string",
            "store": "string",
            "amount": "string",
            "sold_at": "string",
        },
    )
    df["amount"] = df["amount"].str.replace(",", ".", regex=False).astype("float64")
    return df


def read_jsonl_amount_only(path: Path) -> pa.Array:
    with path.open("r", encoding="utf-8") as f:
        vals = [json.loads(line)["amount"] for line in f]
    return pa.array(vals, type=pa.float64())


if __name__ == "__main__":
    df = load_clean_dataframe(CSV_PATH)
    table = pa.Table.from_pandas(df, preserve_index=False)

    # 1. JSON Lines benchmark
    jsonl_write = avg_time(
        lambda: df.to_json(JSONL_PATH, orient="records", lines=True, force_ascii=False)
    )
    jsonl_read_full = avg_time(lambda: pa_json.read_json(JSONL_PATH))
    jsonl_read_col = avg_time(lambda: read_jsonl_amount_only(JSONL_PATH))
    jsonl_size_mb = JSONL_PATH.stat().st_size / (1024 * 1024)

    # 2. Parquet (snappy) benchmark
    snappy_write = avg_time(
        lambda: pq.write_table(table, PARQUET_SNAPPY_PATH, compression="snappy")
    )
    snappy_read_full = avg_time(lambda: pq.read_table(PARQUET_SNAPPY_PATH))
    snappy_read_col = avg_time(
        lambda: pq.read_table(PARQUET_SNAPPY_PATH, columns=["amount"])
    )
    snappy_size_mb = PARQUET_SNAPPY_PATH.stat().st_size / (1024 * 1024)

    # 3. Parquet (zstd) benchmark
    zstd_write = avg_time(
        lambda: pq.write_table(table, PARQUET_ZSTD_PATH, compression="zstd")
    )
    zstd_read_full = avg_time(lambda: pq.read_table(PARQUET_ZSTD_PATH))
    zstd_read_col = avg_time(
        lambda: pq.read_table(PARQUET_ZSTD_PATH, columns=["amount"])
    )
    zstd_size_mb = PARQUET_ZSTD_PATH.stat().st_size / (1024 * 1024)

    csv_size_mb = CSV_PATH.stat().st_size / (1024 * 1024)
    print(f"Orijinal CSV ölçüsü: {csv_size_mb:.2f} MB (Hər müddət {RUNS} ölçmənin ortasıdır)\n")

    header = f"{'Format':<18} | {'Ölçü (MB)':>10} | {'Yazma (s)':>10} | {'Tam Oxu (s)':>12} | {'amount Oxu (s)':>15}"
    print(header)
    print("-" * len(header))
    rows = [
        ("JSON Lines", jsonl_size_mb, jsonl_write, jsonl_read_full, jsonl_read_col),
        ("Parquet (snappy)", snappy_size_mb, snappy_write, snappy_read_full, snappy_read_col),
        ("Parquet (zstd)", zstd_size_mb, zstd_write, zstd_read_full, zstd_read_col),
    ]
    for name, sz, wr, rf, rc in rows:
        print(f"{name:<18} | {sz:>10.2f} | {wr:>10.4f} | {rf:>12.4f} | {rc:>15.4f}")

    # Parquet metadata yoxlanışı (Maraqlı məsləhət)
    pf = pq.ParquetFile(PARQUET_ZSTD_PATH)
    meta = pf.metadata
    amount_stats = meta.row_group(0).column(3).statistics
    print("\n--- Parquet (zstd) Metadata ---")
    print(f"Row groups: {meta.num_row_groups} | Sətir sayı: {meta.num_rows:,}")
    print(f"amount sütunu -> min: {amount_stats.min}, max: {amount_stats.max}")