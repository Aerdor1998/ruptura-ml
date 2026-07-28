"""M5 ingestion: raw Kaggle CSVs -> long-format Parquet (hive-partitioned by store) + DuckDB views.

Raw files under data/raw are never mutated; everything under data/parquet and
data/duckdb is derived and safe to rebuild.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

import duckdb
import polars as pl

SALES_FILE = "sales_train_evaluation.csv"
CALENDAR_FILE = "calendar.csv"
PRICES_FILE = "sell_prices.csv"

SAMPLE_STORE = "CA_1"
SAMPLE_DEPT = "FOODS_3"

# Known M5 series counts, used as ingestion gates when running on the real data.
EXPECTED_SERIES = {"sample": 823, "CA": 12_196, "full": 30_490}

ID_COLS = ["item_id", "dept_id", "cat_id", "store_id", "state_id"]


@dataclass
class IngestSummary:
    scope: str
    n_series: int
    n_days: int
    n_rows: int


def _scope_filter(lf: pl.LazyFrame, scope: str) -> pl.LazyFrame:
    if scope == "sample":
        return lf.filter((pl.col("store_id") == SAMPLE_STORE) & (pl.col("dept_id") == SAMPLE_DEPT))
    if scope == "CA":
        return lf.filter(pl.col("state_id") == "CA")
    if scope == "full":
        return lf
    raise ValueError(f"unknown scope: {scope!r} (expected sample|CA|full)")


def load_calendar(raw_dir: Path) -> pl.DataFrame:
    calendar = pl.read_csv(raw_dir / CALENDAR_FILE)
    return calendar.with_columns(pl.col("date").str.to_date("%Y-%m-%d"))


def sales_to_long(raw_dir: Path, calendar: pl.DataFrame, scope: str) -> pl.DataFrame:
    wide = _scope_filter(pl.scan_csv(raw_dir / SALES_FILE), scope).collect()
    return (
        wide.drop("id")
        .unpivot(index=ID_COLS, variable_name="d", value_name="sold")
        .with_columns(pl.col("sold").cast(pl.Int32))
        .join(calendar.select("d", "date", "wm_yr_wk"), on="d", how="left")
    )


def validate(long: pl.DataFrame, scope: str, check_expected: bool = True) -> IngestSummary:
    if long.is_empty():
        raise ValueError("ingestion produced 0 rows — scope filter matched nothing")
    n_series = long.select("item_id", "store_id").unique().height
    n_days = long["d"].n_unique()
    n_rows = long.height
    problems: list[str] = []
    if n_rows != n_series * n_days:
        problems.append(f"grid incomplete: {n_rows} rows != {n_series} series x {n_days} days")
    if long.select("item_id", "store_id", "d").is_duplicated().any():
        problems.append("duplicate (series, d) rows")
    if long["date"].null_count() > 0:
        problems.append("null dates after calendar join")
    if long["sold"].null_count() > 0:
        problems.append("null sold values")
    if long["sold"].min() < 0:  # type: ignore[operator]
        problems.append("negative sold values")
    if check_expected and n_series != EXPECTED_SERIES[scope]:
        problems.append(
            f"series count {n_series} != expected {EXPECTED_SERIES[scope]} for scope {scope!r}"
        )
    if problems:
        raise ValueError("ingestion validation failed: " + "; ".join(problems))
    return IngestSummary(scope=scope, n_series=n_series, n_days=n_days, n_rows=n_rows)


def load_prices(raw_dir: Path, long: pl.DataFrame) -> pl.DataFrame:
    prices = pl.read_csv(raw_dir / PRICES_FILE)
    keys = long.select("store_id", "item_id").unique()
    return prices.join(keys, on=["store_id", "item_id"], how="semi")


def write_outputs(
    long: pl.DataFrame, calendar: pl.DataFrame, prices: pl.DataFrame, out_dir: Path
) -> None:
    sales_dir = out_dir / "sales"
    if sales_dir.exists():
        shutil.rmtree(sales_dir)  # derived data only; rebuilt below for idempotent re-runs
    out_dir.mkdir(parents=True, exist_ok=True)
    long.write_parquet(sales_dir, partition_by="store_id")
    calendar.write_parquet(out_dir / "calendar.parquet")
    prices.write_parquet(out_dir / "prices.parquet")


def build_warehouse(db_path: Path, parquet_dir: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    sales_glob = (parquet_dir / "sales" / "**" / "*.parquet").as_posix()
    calendar_path = (parquet_dir / "calendar.parquet").as_posix()
    prices_path = (parquet_dir / "prices.parquet").as_posix()
    con = duckdb.connect(str(db_path))
    try:
        con.execute(
            f"CREATE OR REPLACE VIEW sales AS "
            f"SELECT * FROM read_parquet('{sales_glob}', hive_partitioning=1)"
        )
        con.execute(
            f"CREATE OR REPLACE VIEW calendar AS SELECT * FROM read_parquet('{calendar_path}')"
        )
        con.execute(f"CREATE OR REPLACE VIEW prices AS SELECT * FROM read_parquet('{prices_path}')")
        con.execute(
            """
            CREATE OR REPLACE VIEW sales_enriched AS
            SELECT s.*,
                   c.event_name_1, c.event_type_1, c.event_name_2, c.event_type_2,
                   c.snap_CA, c.snap_TX, c.snap_WI,
                   p.sell_price
            FROM sales s
            JOIN calendar c USING (d)
            LEFT JOIN prices p
              ON s.store_id = p.store_id
             AND s.item_id = p.item_id
             AND s.wm_yr_wk = p.wm_yr_wk
            """
        )
    finally:
        con.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest M5 raw CSVs into Parquet + DuckDB")
    parser.add_argument(
        "--scope",
        default=os.environ.get("RUPTURA_SCOPE", "sample"),
        choices=["sample", "CA", "full"],
    )
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args(argv)

    raw_dir = args.data_dir / "raw" / "m5"
    missing = [f for f in (SALES_FILE, CALENDAR_FILE, PRICES_FILE) if not (raw_dir / f).exists()]
    if missing:
        print(
            f"missing raw files in {raw_dir}: {missing}; run `make download` first", file=sys.stderr
        )
        return 1

    calendar = load_calendar(raw_dir)
    long = sales_to_long(raw_dir, calendar, args.scope)
    summary = validate(long, args.scope)
    prices = load_prices(raw_dir, long)
    write_outputs(long, calendar, prices, args.data_dir / "parquet")
    build_warehouse(args.data_dir / "duckdb" / "warehouse.duckdb", args.data_dir / "parquet")
    print(
        f"ingest ok: scope={summary.scope} series={summary.n_series} "
        f"days={summary.n_days} rows={summary.n_rows}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
