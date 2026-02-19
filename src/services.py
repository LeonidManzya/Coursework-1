import json
import logging

import pandas as pd
from decouple import config

logger = logging.getLogger("transaction_search")
logger.setLevel(logging.INFO)

logger.handlers.clear()

file_handler = logging.FileHandler("../logs/services.log", encoding="utf-8")
file_handler.setLevel(logging.INFO)

formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
file_handler.setFormatter(formatter)

logger.addHandler(file_handler)


def load_transactions(file_path: str) -> list[dict] | dict:
    """Загружает транзакции из Excel. Возвращает список словарей или словарь с ошибкой."""
    logger.info(f"Попытка загрузки транзакций из файла: {file_path}")

    try:
        df = pd.read_excel(file_path, engine="openpyxl")
        logger.info(f"Файл успешно загружен, найдено {len(df)} записей")

        required_columns = ["Описание", "Категория"]
        for col in required_columns:
            if col not in df.columns:
                error_msg = f"Нет колонки '{col}' в файле"
                logger.error(error_msg)
                return {"error": error_msg}

        date_cols = ["Дата операции", "Дата платежа"]
        for col in date_cols:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], dayfirst=True, errors="coerce").dt.strftime("%Y-%m-%d %H:%M:%S")
                logger.debug(f"Колонка {col} преобразована в формат даты")

        if "Кэшбэк" in df.columns:
            nan_count = df["Кэшбэк"].isna().sum()
            df["Кэшбэк"] = df["Кэшбэк"].fillna(0)
            logger.info(f"В колонке 'Кэшбэк' заменено {nan_count} значений NaN на 0")

        result = df.to_dict("records")
        logger.info(f"Данные преобразованы в список словарей ({len(result)} записей)")
        return result

    except FileNotFoundError:
        error_msg = "Файл не найден. Проверьте путь к файлу."
        logger.error(error_msg)
        return {"error": error_msg}
    except Exception as e:
        error_msg = f"Ошибка при загрузке файла: {str(e)}"
        logger.error(error_msg)
        return {"error": error_msg}


def search_transactions(transactions: list[dict], query: str) -> dict:
    """Ищет транзакции по запросу в полях «Описание» и «Категория»."""
    logger.info(f"Начало поиска по запросу: '{query}'")

    if not query or not query.strip():
        logger.warning("Получен пустой запрос")
        return {"matched_count": 0, "results": []}

    query_lower = query.strip().lower()
    results = []

    for i, transaction in enumerate(transactions):
        description = str(transaction.get("Описание", "")).lower()
        category = str(transaction.get("Категория", "")).lower()

        if query_lower in description or query_lower in category:
            results.append(transaction)
            logger.debug(f"Найдено совпадение в транзакции {i}")

    logger.info(f"Поиск завершён: найдено {len(results)} совпадений")
    return {"matched_count": len(results), "results": results}


def main():
    """Основная функция программы."""
    logger.info("Запуск программы поиска транзакций")

    try:
        file_path = config("EXCEL_PATH")
        logger.debug(f"Получен путь к файлу из конфигурации: {file_path}")

        transactions = load_transactions(file_path)
        if isinstance(transactions, dict) and "error" in transactions:
            print(f"Ошибка: {transactions['error']}")
            return

        query = input("Введите поисковый запрос: ").strip()
        if not query:
            print("Ошибка: запрос пуст!")
            logger.warning("Пользователь ввёл пустой запрос")
            return

        result = search_transactions(transactions, query)

        print("\nРезультат поиска:")
        print(json.dumps(result, ensure_ascii=False, indent=2))

        output_file = "../reports_json/search_result.json"
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            logger.info(f"Результат поиска сохранён в файл: {output_file}")
        except Exception as e:
            error_msg = f"Ошибка при сохранении файла: {e}"
            print(error_msg)
            logger.error(error_msg)

    except Exception as e:
        error_msg = f"Критическая ошибка в main: {e}"
        print(error_msg)
        logger.critical(error_msg)


if __name__ == "__main__":
    main()
