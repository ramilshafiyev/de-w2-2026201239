from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
from task2_clean import CUSTOMERS_PATH, LOG_PATH, clean_datasets

pd.set_option("display.max_columns", 16)
pd.set_option("display.width", 200)


def main():
    customers, orders, log_df, _ = clean_datasets()

    print("=== TAPŞIRIQ 3: MÜŞTƏRİ VƏ SİFARİŞLƏRİN BİRLƏŞDİRİLMƏSİ ===")

    # 1) Dublikatlı müştəri cədvəli ilə yoxlama
    raw_customers = pd.read_json(CUSTOMERS_PATH, lines=True)
    try:
        orders.merge(raw_customers, on="customer_id", how="left", validate="many_to_one")
    except pd.errors.MergeError as err:
        print(f"Təmizlənməmiş customers ilə validate='many_to_one' xətası: {err}")

    raw_merged = orders.merge(raw_customers, on="customer_id", how="left")
    raw_completed_rev = raw_merged.loc[raw_merged["status"] == "completed", "amount"].sum()

    # 2) Təmizlənmiş customers ilə validate və indicator birləşdirməsi
    merged = orders.merge(
        customers,
        on="customer_id",
        how="left",
        validate="many_to_one",
        indicator=True,
    )

    print("\nBirləşdirmə nəticəsi (_merge.value_counts()):")
    print(merged["_merge"].value_counts())

    orphan_cnt = int((merged["_merge"] == "left_only").sum())
    before_merge_cnt = len(merged)
    valid_orders = merged[merged["_merge"] == "both"].drop(columns=["_merge"]).reset_index(drop=True)

    # Birləşdirmə addımını cleaning_log.csv jurnalına əlavə edirik
    new_row = pd.DataFrame([{
        "addım": "5a. merge: müştərisi tapılmayan (left_only) sifarişlərin çıxarılması",
        "əvvəl_sətir": before_merge_cnt,
        "sonra_sətir": len(valid_orders),
        "təsir_edən_sətir": orphan_cnt,
        "səbəb": "Düzgünlük (referential integrity): customers cədvəlində olmayan customer_id (>2239) şəhər analizində istifadə edilə bilməz",
    }])
    updated_log = pd.concat([log_df, new_row], ignore_index=True)
    updated_log.to_csv(LOG_PATH, index=False, encoding="utf-8")

    clean_completed_rev = valid_orders.loc[valid_orders["status"] == "completed", "amount"].sum()
    print(f"\nDublikat müştərilərin təsiri (completed gəlir): təmiz={clean_completed_rev:,.2f} vs dublikatlı={raw_completed_rev:,.2f} (fərq: +{raw_completed_rev - clean_completed_rev:,.2f})")
    print(f"Yekun etibarlı birləşmiş sifariş sayı: {len(valid_orders)}")

    print("\n" + "=" * 75)
    print("=== TAPŞIRIQ 4: ANALİTİK CƏDVƏLLƏR ===")

    completed = valid_orders[valid_orders["status"] == "completed"].copy()
    completed["month"] = completed["order_date"].dt.to_period("M").astype(str)

    # 4(a) Şəhər x Ay gəlir pivot cədvəli
    pivot = pd.pivot_table(
        completed,
        values="amount",
        index="city",
        columns="month",
        aggfunc="sum",
        fill_value=0.0,
    ).round(2)
    print("\n4(a) Şəhər × Ay gəlir pivot cədvəli (yalnız completed):")
    print(pivot)

    # 4(b) Müştərinin 1-ci və 2-ci sifarişi arasındakı günlərin medianası
    sorted_all = valid_orders.sort_values(["customer_id", "order_date", "order_id"]).copy()
    sorted_all["ord_rank"] = sorted_all.groupby("customer_id").cumcount() + 1
    first_two = sorted_all[sorted_all["ord_rank"].isin([1, 2])].pivot(
        index="customer_id", columns="ord_rank", values="order_date"
    ).dropna()
    median_days_all = float((first_two[2] - first_two[1]).dt.days.median())

    sorted_comp = completed.sort_values(["customer_id", "order_date", "order_id"]).copy()
    sorted_comp["ord_rank"] = sorted_comp.groupby("customer_id").cumcount() + 1
    first_two_comp = sorted_comp[sorted_comp["ord_rank"].isin([1, 2])].pivot(
        index="customer_id", columns="ord_rank", values="order_date"
    ).dropna()
    median_days_comp = float((first_two_comp[2] - first_two_comp[1]).dt.days.median())

    print(f"\n4(b) 1-ci və 2-ci sifariş arasındakı günlərin medianası (bütün etibarlı sifarişlər, n={len(first_two)} müştəri): {median_days_all:.1f} gün")
    print(f"     (Yalnız completed sifarişlər üzrə mediana, n={len(first_two_comp)} müştəri: {median_days_comp:.1f} gün)")

    # 4(c) Gəlirin ən çox olduğu ay və şəhər
    month_totals = completed.groupby("month")["amount"].sum()
    city_totals = completed.groupby("city")["amount"].sum()
    top_month = month_totals.idxmax()
    top_city = city_totals.idxmax()
    peak_city, peak_month = pivot.stack().idxmax()
    peak_val = float(pivot.loc[peak_city, peak_month])

    print(f"\n4(c) Gəlirin ən çox olduğu ay: {top_month} ({month_totals[top_month]:,.2f})")
    print(f"     Gəlirin ən çox olduğu şəhər: {top_city} ({city_totals[top_city]:,.2f})")
    print(f"     Ən yüksək (Şəhər × Ay) xanası: {peak_city} — {peak_month} ({peak_val:,.2f})")


if __name__ == "__main__":
    main()