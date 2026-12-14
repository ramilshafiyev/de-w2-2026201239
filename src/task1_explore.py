import sys
import pandas as pd

CUSTOMERS_PATH = "customers_2026201239.jsonl"
ORDERS_PATH = "orders_2026201239.csv"

pd.set_option("display.max_columns", 10)
pd.set_option("display.width", 120)


def show_customers():
    customers = pd.read_json(CUSTOMERS_PATH, lines=True)
    print("=== CUSTOMERS ===")
    print("Shape:", customers.shape)
    customers.info()
    print("\nEksik dəyərlər (isna().sum()):")
    print(customers.isna().sum())
    print("\nCity value_counts():")
    print(customers["city"].value_counts(dropna=False))


def show_orders():
    orders = pd.read_csv(ORDERS_PATH)
    print("=== ORDERS ===")
    print("Shape:", orders.shape)
    orders.info()
    print("\nEksik dəyərlər (isna().sum()):")
    print(orders.isna().sum())
    print("\nStatus value_counts():")
    print(orders["status"].value_counts(dropna=False))
    print("\nOrders sample(5, random_state=1):")
    print(orders.sample(5, random_state=1))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "orders"
    if mode == "customers":
        show_customers()
    else:
        show_orders()


if __name__ == "__main__":
    main()