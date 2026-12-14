import pandas as pd

CUSTOMERS_PATH = "customers_2026201239.jsonl"
ORDERS_PATH = "orders_2026201239.csv"
LOG_PATH = "cleaning_log.csv"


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

    log_df = pd.DataFrame(logs)
    log_df.to_csv(LOG_PATH, index=False, encoding="utf-8")
    print(log_df.to_string(index=False))


if __name__ == "__main__":
    main()