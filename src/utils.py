import logging
import os

import pandas as pd
import requests
import yfinance as yf

logger = logging.getLogger("app.utils")
logger.setLevel(logging.INFO)

logger.handlers.clear()

file_handler = logging.FileHandler("../logs/utils.log", encoding="utf-8")
file_handler.setLevel(logging.INFO)

formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
file_handler.setFormatter(formatter)

logger.addHandler(file_handler)


def read_operations_from_excel(excel_path: str) -> list[dict]:
    """Читаёт операции из Excel-файла, очищает данные и возвращает список словарей."""
    logger.info(f"Чтение Excel-файла: {excel_path}")

    try:
        if not os.path.exists(excel_path):
            logger.error(f"Файл не найден: {excel_path}")
            return []

        df = pd.read_excel(excel_path)
        logger.debug(f"Прочитано {len(df)} строк из файла")

        df.rename(
            columns={
                "Номер карты": "card_number",
                "Сумма операции": "amount",
                "Описание": "description",
                "Дата операции": "date",
            },
            inplace=True,
        )
        logger.debug("Колонки переименованы")

        required = ["card_number", "amount", "description", "date"]
        missing = [col for col in required if col not in df.columns]
        if missing:
            logger.error(f"Отсутствуют обязательные колонки: {missing}")
            return []

        df["card_number"] = df["card_number"].astype(str)
        df["card_number"] = df["card_number"].str.replace(r"\D", "", regex=True)
        df = df[df["card_number"].str.len() >= 4]
        df["card_number"] = pd.to_numeric(df["card_number"], errors="coerce")
        df = df.dropna(subset=["card_number"])
        df["last_digits"] = df["card_number"].astype(int).astype(str).str[-4:]
        logger.debug("Номера карт очищены и валидированы")

        df["date"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
        df = df.dropna(subset=["date"])
        logger.debug("Даты обработаны и отфильтрованы")

        df["amount"] = (
            df["amount"].astype(str).str.replace(" ", "", regex=False).str.replace(",", ".", regex=False).astype(float)
        )
        df = df[df["amount"] > 0]
        logger.debug(f"После фильтрации осталось {len(df)} операций")

        result = df.to_dict("records")
        logger.info(f"Успешно прочитано {len(result)} валидных операций")
        return result

    except Exception as e:
        logger.error(f"Ошибка при чтении Excel-файла: {e}")
        return []


def get_card_info(operations: list[dict]) -> list[dict]:
    """Анализирует операции по картам и возвращает статистику по каждой карте."""
    logger.info(f"Анализ информации по картам для {len(operations)} операций")

    cards = {}

    for op in operations:
        last_digits = op["last_digits"]

        if last_digits not in cards:
            cards[last_digits] = {"total_spent": 0.0, "cashback": 0.0}

        cards[last_digits]["total_spent"] += op["amount"]
        cards[last_digits]["cashback"] += round(op["amount"] * 0.01, 2)

    result = []
    for last_digits, data in cards.items():
        result.append(
            {"last_digits": last_digits, "total_spent": round(data["total_spent"], 2), "cashback": data["cashback"]}
        )

    logger.info(f"Сформировано {len(result)} карт с аналитикой")
    return result


def get_top_transactions(operations: list[dict], n: int = 5) -> list[dict]:
    """Возвращает топ‑N транзакций по сумме."""
    logger.info(f"Формирование топ-{n} транзакций")

    if not operations:
        logger.warning("Список операций пуст")
        return []

    for op in operations:
        desc = op["description"].lower()
        if "перевод" in desc or "перев" in desc:
            op["category"] = "Переводы"
        elif "покупка" in desc or "магазин" in desc or "супермаркет" in desc:
            op["category"] = "Покупки"
        elif "снятие" in desc or "наличные" in desc:
            op["category"] = "Снятие наличных"
        elif "оплата" in desc or "коммунальные" in desc or "интернет" in desc:
            op["category"] = "Оплата услуг"
        else:
            op["category"] = "Прочее"
    logger.debug("Транзакции категоризированы")

    sorted_ops = sorted(operations, key=lambda x: x["amount"], reverse=True)[:n]
    logger.debug(f"Выбрано топ-{len(sorted_ops)} транзакций")

    result = []
    for op in sorted_ops:
        date_str = op["date"].strftime("%d.%m.%Y")
        result.append(
            {
                "date": date_str,
                "amount": round(op["amount"], 2),
                "category": op["category"],
                "description": op["description"],
            }
        )

    logger.info(f"Топ-{n} транзакций сформирован успешно")
    return result


def get_exchange_rates(api_url: str) -> dict:
    """Получает актуальные курсы валют из внешнего API."""
    logger.info(f"Запрос курсов валют из API: {api_url}")
    try:
        response = requests.get(api_url)
        if response.status_code == 200:
            data = response.json()
            rates = {k: round(v, 4) for k, v in data["rates"].items() if k in ["USD", "EUR", "RUB"]}
            logger.info(f"Получено {len(rates)} курсов валют")
            return rates
        else:
            error_msg = f"HTTP {response.status_code}"
            logger.error(f"Ошибка API: {error_msg}")
            return {"error": error_msg}
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Исключение при запросе курсов валют: {error_msg}")
        return {"error": error_msg}


def get_sp500_stocks() -> dict:
    """Получает текущие цены акций из списка S&P 500."""
    symbols = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
    logger.info(f"Запрашиваю цены для {len(symbols)} акций: {symbols}")

    result = {}
    for symbol in symbols:
        try:
            logger.debug(f"Запрос данных для акции: {symbol}")
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="1d")
            if not hist.empty:
                price = hist["Close"].iloc[0]
                result[symbol] = round(price, 2)
                logger.debug(f"Цена {symbol}: {price}")
            else:
                result[symbol] = None
                logger.warning(f"Нет данных для акции {symbol}")
        except Exception as e:
            result[symbol] = None
            logger.error(f"Ошибка получения данных для {symbol}: {e}")

    logger.info("Получение цен акций S&P 500 завершено")
    return result
