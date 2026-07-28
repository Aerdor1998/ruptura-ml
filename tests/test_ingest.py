from datetime import date, timedelta
from pathlib import Path

import duckdb
import polars as pl
import pytest

from ruptura.ingest import (
    build_warehouse,
    load_calendar,
    load_prices,
    sales_to_long,
    validate,
    write_outputs,
)

N_DAYS = 14

SERIES = [
    ("FOODS_3_001", "FOODS_3", "FOODS", "CA_1", "CA"),
    ("FOODS_3_002", "FOODS_3", "FOODS", "CA_1", "CA"),
    ("HOBBIES_1_001", "HOBBIES_1", "HOBBIES", "CA_1", "CA"),
    ("FOODS_3_001", "FOODS_3", "FOODS", "TX_1", "TX"),
    ("FOODS_3_002", "FOODS_3", "FOODS", "TX_1", "TX"),
    ("HOBBIES_1_001", "HOBBIES_1", "HOBBIES", "TX_1", "TX"),
]


def _write_raw(raw: Path) -> None:
    raw.mkdir(parents=True)
    days = [f"d_{i}" for i in range(1, N_DAYS + 1)]
    start = date(2011, 1, 29)
    pl.DataFrame(
        {
            "date": [(start + timedelta(days=i)).isoformat() for i in range(N_DAYS)],
            "wm_yr_wk": [11101 if i < 7 else 11102 for i in range(N_DAYS)],
            "weekday": ["Saturday"] * N_DAYS,
            "wday": [1] * N_DAYS,
            "month": [1] * N_DAYS,
            "year": [2011] * N_DAYS,
            "d": days,
            "event_name_1": [None] * N_DAYS,
            "event_type_1": [None] * N_DAYS,
            "event_name_2": [None] * N_DAYS,
            "event_type_2": [None] * N_DAYS,
            "snap_CA": [1] * N_DAYS,
            "snap_TX": [0] * N_DAYS,
            "snap_WI": [0] * N_DAYS,
        }
    ).write_csv(raw / "calendar.csv")

    rows = []
    for r, (item, dept, cat, store, state) in enumerate(SERIES):
        row: dict[str, object] = {
            "id": f"{item}_{store}_evaluation",
            "item_id": item,
            "dept_id": dept,
            "cat_id": cat,
            "store_id": store,
            "state_id": state,
        }
        for i, dcol in enumerate(days):
            row[dcol] = (r + i) % 5
        rows.append(row)
    pl.DataFrame(rows).write_csv(raw / "sales_train_evaluation.csv")

    pl.DataFrame(
        {
            "store_id": ["CA_1", "CA_1", "CA_1", "CA_1", "TX_1"],
            "item_id": [
                "FOODS_3_001",
                "FOODS_3_002",
                "FOODS_3_002",
                "HOBBIES_1_001",
                "FOODS_3_001",
            ],
            "wm_yr_wk": [11102, 11101, 11102, 11101, 11101],
            "sell_price": [2.5, 1.0, 1.25, 9.99, 2.75],
        }
    ).write_csv(raw / "sell_prices.csv")


@pytest.fixture()
def raw_dir(tmp_path: Path) -> Path:
    raw = tmp_path / "raw"
    _write_raw(raw)
    return raw


def test_sample_scope_keeps_only_ca1_foods3(raw_dir: Path) -> None:
    long = sales_to_long(raw_dir, load_calendar(raw_dir), "sample")
    assert long.select("item_id", "store_id").unique().height == 2
    assert long.height == 2 * N_DAYS
    assert long["store_id"].unique().to_list() == ["CA_1"]
    assert long["dept_id"].unique().to_list() == ["FOODS_3"]


def test_full_grid_is_complete_and_dated(raw_dir: Path) -> None:
    long = sales_to_long(raw_dir, load_calendar(raw_dir), "full")
    summary = validate(long, "full", check_expected=False)
    assert summary.n_rows == len(SERIES) * N_DAYS
    assert long["date"].dtype == pl.Date
    assert long["date"].null_count() == 0
    assert long["sold"].dtype == pl.Int32


def test_validate_rejects_wrong_series_count_on_real_scopes(raw_dir: Path) -> None:
    long = sales_to_long(raw_dir, load_calendar(raw_dir), "sample")
    with pytest.raises(ValueError, match="series count"):
        validate(long, "sample", check_expected=True)


def test_validate_rejects_incomplete_grid(raw_dir: Path) -> None:
    long = sales_to_long(raw_dir, load_calendar(raw_dir), "full")
    with pytest.raises(ValueError, match="grid incomplete"):
        validate(long.head(long.height - 1), "full", check_expected=False)


def test_warehouse_views_and_price_nulls(raw_dir: Path, tmp_path: Path) -> None:
    calendar = load_calendar(raw_dir)
    long = sales_to_long(raw_dir, calendar, "sample")
    prices = load_prices(raw_dir, long)
    out = tmp_path / "parquet"
    write_outputs(long, calendar, prices, out)
    db = tmp_path / "duckdb" / "warehouse.duckdb"
    build_warehouse(db, out)
    con = duckdb.connect(str(db))
    try:
        assert con.sql("SELECT count(*) FROM sales").fetchone()[0] == long.height
        # FOODS_3_001@CA_1 has no price row for week 11101 -> 7 days with null sell_price
        nulls = con.sql(
            "SELECT count(*) FROM sales_enriched "
            "WHERE item_id = 'FOODS_3_001' AND sell_price IS NULL"
        ).fetchone()[0]
        assert nulls == 7
        # semi-join keeps only prices for series inside the scope
        assert con.sql("SELECT count(*) FROM prices WHERE store_id = 'TX_1'").fetchone()[0] == 0
    finally:
        con.close()
