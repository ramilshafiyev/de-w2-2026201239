import time
import pandas as pd
import polars as pl

CUSTOMERS_PATH = "customers_2026201239.jsonl"
ORDERS_PATH = "orders_2026201239.csv"


def run_pandas_pipeline() -> pd.DataFrame:
    customers = pd.read_json(CUSTOMERS_PATH, lines=True).drop_duplicates()
    orders = pd.read_csv(ORDERS_PATH).drop_duplicates()

    city_map = {
        "bakı": "Bakı",
        "baki": "Bakı",
        "baku": "Bakı",
        "gəncə": "Gəncə",
        "gence": "Gəncə",
        "ganja": "Gəncə",
        "sumqayıt": "Sumqayıt",
        "sumgait": "Sumqayıt",
        "lənkəran": "Lənkəran",
        "lankaran": "Lənkəran",
    }
    customers["city"] = customers["city"].str.strip().str.lower().map(city_map)
    orders["status"] = orders["status"].str.strip().str.lower()
    orders = orders.dropna(subset=["amount"])
    orders = orders[(orders["amount"] > 0) & (orders["amount"] <= 1000.0)].copy()
    orders["order_date"] = pd.to_datetime(orders["order_date"], format="%d.%m.%Y")
    orders = orders[orders["order_date"] <= pd.Timestamp("2026-12-31")]

    merged = orders.merge(customers, on="customer_id", how="inner", validate="many_to_one")
    completed = merged[merged["status"] == "completed"].copy()
    completed["month"] = completed["order_date"].dt.to_period("M").astype(str)

    res = (
        completed.groupby(["city", "month"], as_index=False)["amount"]
        .sum()
        .sort_values(["city", "month"])
        .reset_index(drop=True)
    )
    return res


def build_polars_lazy_query() -> pl.LazyFrame:
    city_map = {
        "bakı": "Bakı",
        "baki": "Bakı",
        "baku": "Bakı",
        "gəncə": "Gəncə",
        "gence": "Gəncə",
        "ganja": "Gəncə",
        "sumqayıt": "Sumqayıt",
        "sumgait": "Sumqayıt",
        "lənkəran": "Lənkəran",
        "lankaran": "Lənkəran",
    }

    customers_lf = (
        pl.scan_ndjson(CUSTOMERS_PATH)
        .unique()
        .select([
            pl.col("customer_id"),
            pl.col("city")
            .str.strip_chars()
            .str.to_lowercase()
            .replace_strict(city_map, default=None)
            .alias("city"),
        ])
    )

    orders_lf = (
        pl.scan_csv(ORDERS_PATH, null_values=["N/A"])
        .unique()
        .with_columns([
            pl.col("status").str.strip_chars().str.to_lowercase(),
            pl.col("order_date").str.to_date("%d.%m.%Y"),
        ])
        .filter(
            (pl.col("amount").is_not_null())
            & (pl.col("amount") > 0)
            & (pl.col("amount") <= 1000.0)
            & (pl.col("order_date") <= pl.date(2026, 12, 31))
            & (pl.col("status") == "completed")
        )
        .with_columns(pl.col("order_date").dt.strftime("%Y-%m").alias("month"))
    )

    query = (
        orders_lf.join(customers_lf, on="customer_id", how="inner")
        .group_by(["city", "month"])
        .agg(pl.col("amount").sum().round(2).alias("amount"))
        .sort(["city", "month"])
    )
    return query


def main():
    runs = 5

    # Warm-up
    pd_res = run_pandas_pipeline()
    pl_query = build_polars_lazy_query()
    pl_res = pl_query.collect()

    pd_times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        pd_res = run_pandas_pipeline()
        pd_times.append(time.perf_counter() - t0)

    pl_times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        pl_res = build_polars_lazy_query().collect()
        pl_times.append(time.perf_counter() - t0)

    pd_avg = sum(pd_times) / runs
    pl_avg = sum(pl_times) / runs
    speedup = pd_avg / pl_avg

    pd_total = float(pd_res["amount"].sum())
    pl_total = float(pl_res["amount"].sum())

    print("=== TAPŞIRIQ 5: PANDAS VS POLARS LAZY API MÜQAYİSƏSİ ===")
    print(f"Təkrar sayı: {runs} dəfə")
    print(f"Pandas orta icra müddəti:      {pd_avg * 1000:.2f} ms ({pd_avg:.4f} san)")
    print(f"Polars Lazy orta icra müddəti: {pl_avg * 1000:.2f} ms ({pl_avg:.4f} san)")
    print(f"Sürət fərqi (Speedup):         Polars {speedup:.2f}x daha sürətlidir")
    print(f"Yekun completed gəlir yoxlaması -> Pandas: {pd_total:,.2f} | Polars: {pl_total:,.2f}")

    print("\n=== POLARS LAZY EXPLAIN() PLANI ===")
    print(pl_query.explain())


if __name__ == "__main__":
    main()