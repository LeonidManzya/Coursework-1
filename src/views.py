import json
from datetime import datetime

import pandas as pd
import requests
import yfinance as yf
from decouple import config

EXCEL_PATH = config('EXCEL_PATH')
CURRENCY_API_URL = config('CURRENCY_API_URL')


def get_greeting(hour):
    """Возвращает приветствие в зависимости от времени суток."""

    if 5 <= hour < 12:
        return "Доброе утро"
    elif 12 <= hour < 17:
        return "Добрый день"
    elif 17 <= hour < 22:
        return "Добрый вечер"
    else:
        return "Доброй ночи"


def read_operations_from_excel():
    """Читает операции из Excel‑файла и возвращает список транзакций."""

    try:
        df = pd.read_excel(EXCEL_PATH)
        required_columns = [
            "Номер карты",
            "Сумма операции",
            "Описание",
            "Дата операции",
        ]
        if not all(col in df.columns for col in required_columns):
            missing = [col for col in required_columns if col not in df.columns]
            raise ValueError(f"Не хватает колонок: {missing}")

        df.rename(
            columns={
                "Номер карты": "card_number",
                "Сумма операции": "amount",
                "Описание": "description",
                "Дата операции": "date",
            },
            inplace=True,
        )

        df["date"] = pd.to_datetime(
            df["date"], format="%d.%m.%Y %H:%M", errors="coerce"  # для строк с точкой
        )

        df = df.dropna(subset=["date"])

        df = df[df["amount"] > 0]

        return df.to_dict("records")

    except FileNotFoundError:
        raise FileNotFoundError(f"Файл не найден: {EXCEL_PATH}")
    except Exception as e:
        raise Exception(f"Ошибка чтения Excel: {e}")


def get_card_info(operations):
    """Собирает статистику по картам: общие траты и кешбэк."""

    cards = {}

    for op in operations:
        card_num = str(op["card_number"])
        last_4 = card_num[-4:]

        if last_4 not in cards:
            cards[last_4] = {"total_spent": 0.0}

        cards[last_4]["total_spent"] += op["amount"]

    result = []
    for last_4, data in cards.items():
        total = round(data["total_spent"], 2)
        cashback = int(total // 100)
        result.append(
            {"last_4_digits": last_4, "total_spent": total, "cashback": cashback}
        )
    return result


def get_top_transactions(operations, n=5):
    """Возвращает топ‑N транзакций по сумме."""

    sorted_ops = sorted(operations, key=lambda x: x["amount"], reverse=True)
    top = []
    for op in sorted_ops[:n]:
        top.append(
            {
                "card_last_4": str(op["card_number"])[-4:],
                "amount": round(op["amount"], 2),
                "description": op["description"],
                "date": op["date"].strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
    return top


def get_exchange_rates():
    """Получает актуальные курсы валют из внешнего API."""

    try:
        response = requests.get(CURRENCY_API_URL)
        if response.status_code == 200:
            data = response.json()
            rates = {
                k: round(v, 4)
                for k, v in data["rates"].items()
                if k in ["USD", "EUR", "RUB"]
            }
            return rates
        else:
            return {"error": f"HTTP {response.status_code}"}
    except Exception as e:
        return {"error": str(e)}


def get_sp500_stocks():
    """Получает текущие цены акций из списка S&P 500 (выборочные тикеры).
       Использует yfinance для запроса исторических данных за последний день."""

    symbols = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
    result = {}

    for symbol in symbols:
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="1d")
            if not hist.empty:
                price = hist["Close"].iloc[0]
                result[symbol] = round(price, 2)
            else:
                result[symbol] = None
        except Exception:
            result[symbol] = None

    return result


def main(input_datetime_str):
    try:
        dt = datetime.strptime(input_datetime_str, "%Y-%m-%d %H:%M:%S")
        hour = dt.hour

        operations = read_operations_from_excel()

        response = {
            "greeting": get_greeting(hour),
            "cards": get_card_info(operations),
            "top_transactions": get_top_transactions(operations, 5),
            "exchange_rates": get_exchange_rates(),
            "sp500_stocks": get_sp500_stocks(),
        }

        return json.dumps(response, ensure_ascii=False, indent=2)

    except ValueError as e:
        return json.dumps({"error": f"Неверный формат даты: {e}"}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


if __name__ == "__main__":
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(main(current_time))
