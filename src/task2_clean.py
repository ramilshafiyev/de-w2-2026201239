import re
import pandas as pd

CUSTOMERS_PATH = "customers_2026201239.jsonl"
ORDERS_PATH = "orders_2026201239.csv"
LOG_PATH = "cleaning_log.csv"

# Sözlü savunmada kolayca değiştirebilmek için parametrik ayarlar:
REMOVE_OUTLIERS = True
OUTLIER_THRESHOLD = 1000.0

CITY_MAP = {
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


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", str(raw))
    if digits.startswith("994"):
        return "+" + digits
    if digits.startswith("0"):
        return "+994" + digits[1:]
    return "+" + digits


def add_log(logs, step_name, before_cnt, after_cnt, affected_cnt, reason):
    logs.append({
        "addım": step_name,
        "əvvəl_sətir": before_cnt,
        "sonra_sətir": after_cnt,
        "təsir_edən_sətir": affected_cnt,
        "səbəb": reason,
    })


def clean_datasets(remove_outliers: bool = REMOVE_OUTLIERS, threshold: float = OUTLIER_THRESHOLD):
    customers = pd.read_json(CUSTOMERS_PATH, lines=True)
    orders = pd.read_csv(ORDERS_PATH)
    logs = []

    # 1. UNİKALLIQ: Tam dublikat sətirlərin silinməsi
    b_cust = len(customers)
    dup_cust = int(customers.duplicated().sum())
    customers = customers.drop_duplicates().reset_index(drop=True)
    add_log(logs, "1a. customers: dublikatların silinməsi", b_cust, len(customers), dup_cust,
            "Unikallıq: eyni müştəri qeydinin təkrarlanması (merge zamanı gəliri şişirtməsin deyə)")

    b_ord = len(orders)
    dup_ord = int(orders.duplicated().sum())
    orders = orders.drop_duplicates().reset_index(drop=True)
    add_log(logs, "1b. orders: dublikatların silinməsi", b_ord, len(orders), dup_ord,
            "Unikallıq: eyni sifariş sətrinin CSV-yə iki dəfə yazılması")

    # 2. ARDICILLIQ: city, phone və status standartlaşdırılması
    clean_city = customers["city"].str.strip().str.lower().map(CITY_MAP)
    changed_city = int((customers["city"] != clean_city).sum())
    customers["city"] = clean_city
    add_log(logs, "2a. customers: city standartlaşdırılması", len(customers), len(customers), changed_city,
            "Ardıcıllıq: BAKU/baki/boşluqlu yazılışların vahid Azərbaycan adlarına çevrilməsi")

    clean_phone = customers["phone"].apply(normalize_phone)
    changed_phone = int((customers["phone"] != clean_phone).sum())
    customers["phone"] = clean_phone
    add_log(logs, "2b. customers: phone formatının eyniləşdirilməsi", len(customers), len(customers), changed_phone,
            "Ardıcıllıq: +994 50 / 050- / (055) formatlarının +994XXXXXXXXX standartına salınması")

    clean_status = orders["status"].str.strip().str.lower()
    changed_status = int((orders["status"] != clean_status).sum())
    orders["status"] = clean_status
    add_log(logs, "2c. orders: status registrinin eyniləşdirilməsi", len(orders), len(orders), changed_status,
            "Ardıcıllıq: Completed və completed dəyərlərinin vahid kiçik hərfə salınması")

    # 3. TAMLIK, DÜZGÜNLÜK VƏ VAXTINDA OLMA
    missing_email = int(customers["email"].isna().sum())
    add_log(logs, "3a. customers: boş email qeydlərinin saxlanması", len(customers), len(customers), missing_email,
            "Tamlıq: email boş olsa da müştəri ID və şəhər məlumatı gəlir analizi üçün lazımdır")

    b_ord = len(orders)
    na_amt = int(orders["amount"].isna().sum())
    orders = orders.dropna(subset=["amount"]).reset_index(drop=True)
    add_log(logs, "3b. orders: boş (NaN) amount sətirlərinin silinməsi", b_ord, len(orders), na_amt,
            "Tamlıq: məbləği N/A olan sifarişləri orta qiymətlə doldurmaq gəliri saxtalaşdırar")

    b_ord = len(orders)
    neg_amt = int((orders["amount"] <= 0).sum())
    orders = orders[orders["amount"] > 0].reset_index(drop=True)
    add_log(logs, "3c. orders: mənfi amount sətirlərinin silinməsi", b_ord, len(orders), neg_amt,
            "Düzgünlük: mənfi məbləğli sifarişlər etibarsız satış qeydidir")

    orders["order_date"] = pd.to_datetime(orders["order_date"], format="%d.%m.%Y")
    b_ord = len(orders)
    future_mask = orders["order_date"] > pd.Timestamp("2026-12-31")
    future_cnt = int(future_mask.sum())
    orders = orders[~future_mask].reset_index(drop=True)
    add_log(logs, "3d. orders: gələcək tarixli (2027) sətirlərin silinməsi", b_ord, len(orders), future_cnt,
            "Vaxtında olma: 2026 hesabat dövründən sonrakı (15.03.2027) tarixlərin çıxarılması")

    # 4. DƏQİQLİK (ACCURACY): Kəskin outlier-lərin (amt * 500) silinməsi
    b_ord = len(orders)
    outlier_mask = orders["amount"] > threshold
    outlier_cnt = int(outlier_mask.sum())
    outlier_sum = float(orders.loc[outlier_mask, "amount"].sum())
    total_before_outlier = float(orders["amount"].sum())

    if remove_outliers:
        orders = orders[~outlier_mask].reset_index(drop=True)
        add_log(logs, f"4a. orders: outlier sətirlərin silinməsi (amount > {threshold:.0f})",
                b_ord, len(orders), outlier_cnt,
                "Dəqiqlik: 500x vurulmuş texniki xəta məbləğlərinin (outlier) gəliri təhrif etməməsi üçün")
    else:
        add_log(logs, f"4a. orders: outlier sətirlərin saxlanması (amount > {threshold:.0f})",
                b_ord, len(orders), outlier_cnt,
                "Dəqiqlik: outlier-lər saxlanıldı")

    log_df = pd.DataFrame(logs)
    stats = {
        "outlier_cnt": outlier_cnt,
        "outlier_sum": outlier_sum,
        "total_before_outlier": total_before_outlier,
        "outlier_share_pct": (outlier_sum / total_before_outlier * 100) if total_before_outlier else 0.0,
    }
    return customers, orders, log_df, stats


def main():
    customers, orders, log_df, stats = clean_datasets()
    log_df.to_csv(LOG_PATH, index=False, encoding="utf-8")
    print(log_df.to_string(index=False))
    print(
        f"\nOutlier xülasəsi (> {OUTLIER_THRESHOLD:.0f}): {stats['outlier_cnt']} sətir | "
        f"Məbləğ cəmi: {stats['outlier_sum']:,.2f} ({stats['outlier_share_pct']:.2f}% ümumi məbləğin)"
    )
    print(f"Təmizlənmiş yekun sətir sayı -> customers: {len(customers)}, orders: {len(orders)}")


if __name__ == "__main__":
    main()