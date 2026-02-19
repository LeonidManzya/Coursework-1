import json
import logging
from datetime import datetime

from decouple import config

import utils

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("../logs/views.log", encoding="utf-8")],
)
logger = logging.getLogger(__name__)

EXCEL_PATH = config("EXCEL_PATH")
CURRENCY_API_URL = config("CURRENCY_API_URL")


def get_greeting(hour: int) -> str:
    """Возвращает приветствие в зависимости от времени суток."""
    if 5 <= hour < 12:
        greeting = "Доброе утро"
    elif 12 <= hour < 17:
        greeting = "Добрый день"
    elif 17 <= hour < 22:
        greeting = "Добрый вечер"
    else:
        greeting = "Доброй ночи"
    logger.debug(f"Определено приветствие для часа {hour}: {greeting}")
    return greeting


def main(input_datetime_str: str) -> str:
    try:
        logger.info(f"Запуск main() с датой: {input_datetime_str}")

        dt = datetime.strptime(input_datetime_str, "%Y-%m-%d %H:%M:%S")
        hour = dt.hour
        logger.debug(f"Распарсенная дата: {dt}, час: {hour}")

        logger.info("Чтение операций из Excel...")
        operations = utils.read_operations_from_excel(EXCEL_PATH)
        logger.info(f"Прочитано {len(operations)} операций из Excel")

        logger.info("Получение информации о картах...")
        cards = utils.get_card_info(operations)
        logger.info(f"Обработано {len(cards)} карт")

        logger.info("Получение топ‑5 транзакций...")
        top_transactions = utils.get_top_transactions(operations, 5)
        logger.info(f"Получено {len(top_transactions)} топ‑транзакций")

        logger.info("Получение курсов валют...")
        exchange_rates = utils.get_exchange_rates(CURRENCY_API_URL)
        if exchange_rates:
            logger.info(f"Получено {len(exchange_rates)} курсов валют")
        else:
            logger.warning("Не удалось получить курсы валют")

        logger.info("Получение акций S&P 500...")
        sp500_stocks = utils.get_sp500_stocks()
        if sp500_stocks:
            logger.info(f"Получено {len(sp500_stocks)} акций S&P 500")
        else:
            logger.warning("Не удалось получить данные по акциям S&P 500")

        response = {
            "greeting": get_greeting(hour),
            "cards": cards,
            "top_transactions": top_transactions,
            "exchange_rates": exchange_rates,
            "sp500_stocks": sp500_stocks,
        }

        logger.info("Формирование итогового ответа завершено")
        return json.dumps(response, ensure_ascii=False, indent=2)

    except ValueError as e:
        error_msg = f"Неверный формат даты: {e}"
        logger.error(error_msg)
        return json.dumps({"error": error_msg}, ensure_ascii=False)
    except Exception as e:
        error_msg = f"Неожиданная ошибка в main(): {e}"
        logger.critical(error_msg, exc_info=True)
        return json.dumps({"error": error_msg}, ensure_ascii=False)
