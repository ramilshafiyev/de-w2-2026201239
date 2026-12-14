import re
import pandas as pd

CUSTOMERS_PATH = "customers_2026201239.jsonl"
ORDERS_PATH = "orders_2026201239.csv"
LOG_PATH = "cleaning_log.csv"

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


def main():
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

    log_df = pd.DataFrame(logs)
    log_df.to_csv(LOG_PATH, index=False, encoding="utf-8")
    print(log_df.to_string(index=False))


if __name__ == "__main__":
    main()