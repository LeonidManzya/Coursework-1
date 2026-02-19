import json
import logging
import os
from datetime import datetime, timedelta
from functools import wraps
from typing import Callable, Optional

import pandas as pd
from decouple import config

logger = logging.getLogger("app.report")
logger.setLevel(logging.INFO)

logger.handlers.clear()

file_handler = logging.FileHandler("../logs/report.log", encoding="utf-8")
file_handler.setLevel(logging.INFO)
formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
file_handler.setFormatter(formatter)

logger.addHandler(file_handler)


def save_report(filename: Optional[str] = None):
    """Декоратор: сохраняет результат функции в JSON-файл."""

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            logger.info(f"Вызов функции {func.__name__} с аргументами {args}, {kwargs}")
            result = func(*args, **kwargs)

            script_dir = os.path.dirname(os.path.abspath(__file__))  # путь к src/
            root_dir = os.path.dirname(script_dir)  # поднимаемся на уровень выше — в корень проекта
            reports_dir = os.path.join(root_dir, "reports_json")

            os.makedirs(reports_dir, exist_ok=True)

            if filename is None:
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = os.path.join(reports_dir, f"report_{ts}.json")
            else:
                output_file = os.path.join(reports_dir, filename)

            def convert_timestamps(obj):
                """Рекурсивно преобразует Timestamp в строки."""
                if isinstance(obj, pd.Timestamp):
                    return obj.strftime("%Y-%m-%d %H:%M:%S")
                elif isinstance(obj, dict):
                    return {k: convert_timestamps(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [convert_timestamps(element) for element in obj]
                elif pd.api.types.is_datetime64_any_dtype(obj):
                    return obj.astype(str).replace("NaT", "")
                else:
                    return obj

            try:
                if isinstance(result, pd.DataFrame):
                    data = result.to_dict("records")
                    cleaned_data = [convert_timestamps(row) for row in data]
                else:
                    cleaned_data = convert_timestamps(result)

                with open(output_file, "w", encoding="utf-8") as f:
                    json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
                logger.info(f"Отчёт успешно сохранён: {output_file}")
            except Exception as e:
                logger.error(f"Ошибка при сохранении отчёта {output_file}: {e}")
                raise

            return result

        return wrapper

    return decorator


@save_report()
def spending_by_category(transactions: pd.DataFrame, category: str, date: Optional[str] = None) -> pd.DataFrame:
    """Возвращает транзакции по категории за последние 3 месяца."""
    logger.info(f"Фильтрация транзакций по категории '{category}', дата: {date}")

    for col in ["Категория", "Дата операции"]:
        if col not in transactions.columns:
            logger.error(f"Отсутствует колонка: {col}")
            raise ValueError(f"Отсутствует колонка: {col}")

    transactions["Категория"] = transactions["Категория"].astype(str)
    filtered = transactions[transactions["Категория"].str.contains(category, case=False, na=False)]

    if filtered.empty:
        logger.warning("Транзакции по указанной категории не найдены")
        return pd.DataFrame()

    if date is None:
        ref_date = datetime.now()
        logger.debug("Используется текущая дата как опорная")
    else:
        for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
            try:
                ref_date = datetime.strptime(date, fmt)
                logger.debug(f"Дата преобразована по формату: {fmt}")
                break
            except ValueError:
                continue
        else:
            error_msg = "Неверный формат даты. Используйте YYYY-MM-DD или DD.MM.YYYY"
            logger.error(error_msg)
            raise ValueError(error_msg)

    start_date = ref_date - timedelta(days=90)
    logger.debug(f"Период фильтрации: с {start_date} по {ref_date}")

    filtered = filtered.copy()
    filtered.loc[:, "Дата операции"] = pd.to_datetime(filtered["Дата операции"], dayfirst=True, errors="coerce")

    result = filtered[(filtered["Дата операции"] >= start_date) & (filtered["Дата операции"] <= ref_date)].copy()

    logger.info(f"Найдено {len(result)} транзакций за указанный период")
    return result.sort_values("Дата операции", ascending=False).reset_index(drop=True)


def run_report():
    """Интерактивный запуск отчёта: ввод параметров, выполнение, вывод результата."""
    logger.info("Запуск интерактивного отчёта")

    try:
        file_path = config("EXCEL_PATH")
        logger.debug(f"Загружается файл: {file_path}")

        df = pd.read_excel(file_path)
        logger.info(f"Данные загружены: {len(df)} записей")

        category = input("Категория для поиска: ").strip()
        if not category:
            logger.error("Категория не указана пользователем")
            print("Ошибка: категория не указана")
            return

        date_input = input("Дата (YYYY-MM-DD или DD.MM.YYYY, пусто — сегодня): ").strip()

        report = spending_by_category(df, category, date=date_input if date_input else None)

        if report.empty:
            logger.warning("Транзакции не найдены по заданным параметрам")
            print("Транзакции не найдены")
        else:
            logger.info(f"Успешно найдено: {len(report)} транзакций")
            print("\nПервые 5 записей:")
            print(report.head())

    except FileNotFoundError as e:
        logger.error(f"Файл не найден: {e}")
        print("Ошибка: файл не найден")
    except ValueError as e:
        logger.error(f"Ошибка ввода: {e}")
        print(f"Ошибка ввода: {e}")
    except Exception as e:
        logger.error(f"Неожиданная ошибка: {e}")
        print(f"Неожиданная ошибка: {e}")


if __name__ == "__main__":
    run_report()
