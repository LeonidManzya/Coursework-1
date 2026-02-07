import json
from datetime import datetime, timedelta
from functools import wraps
from typing import Callable, Optional

import pandas as pd


def save_report(filename: Optional[str] = None):
    """Декоратор: сохраняет результат функции в JSON-файл."""

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)

            if filename is None:
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = f"report_{ts}.json"
            else:
                output_file = filename

            def convert_timestamps(obj):
                """Рекурсивно преобразует Timestamp в строки."""
                if isinstance(obj, pd.Timestamp):
                    return obj.strftime("%Y-%m-%d %H:%M:%S")  # Формат даты
                elif isinstance(obj, dict):
                    return {k: convert_timestamps(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [convert_timestamps(element) for element in obj]
                elif pd.api.types.is_datetime64_any_dtype(obj):
                    return obj.astype(str).replace("NaT", "")
                else:
                    return obj

            if isinstance(result, pd.DataFrame):
                data = result.to_dict("records")
                cleaned_data = [convert_timestamps(row) for row in data]
            else:
                cleaned_data = convert_timestamps(result)

            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(cleaned_data, f, ensure_ascii=False, indent=2)

            print(f"Отчёт сохранён: {output_file}")
            return result

        return wrapper

    return decorator


@save_report()
def spending_by_category(
    transactions: pd.DataFrame, category: str, date: Optional[str] = None
) -> pd.DataFrame:
    """Возвращает транзакции по категории за последние 3 месяца."""
    for col in ["Категория", "Дата операции"]:
        if col not in transactions.columns:
            raise ValueError(f"Отсутствует колонка: {col}")

    transactions["Категория"] = transactions["Категория"].astype(str)
    filtered = transactions[
        transactions["Категория"].str.contains(category, case=False, na=False)
    ]

    if filtered.empty:
        return pd.DataFrame()

    if date is None:
        ref_date = datetime.now()
    else:
        for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
            try:
                ref_date = datetime.strptime(date, fmt)
                break
            except ValueError:
                continue
        else:
            raise ValueError(
                "Неверный формат даты. " "Используйте YYYY-MM-DD или DD.MM.YYYY"
            )

    start_date = ref_date - timedelta(days=90)

    filtered = filtered.copy()
    filtered.loc[:, "Дата операции"] = pd.to_datetime(
        filtered["Дата операции"], dayfirst=True, errors="coerce"
    )

    result = filtered[
        (filtered["Дата операции"] >= start_date)
        & (filtered["Дата операции"] <= ref_date)
    ].copy()

    return result.sort_values("Дата операции", ascending=False).reset_index(drop=True)


def run_report():
    """Интерактивный запуск отчёта: ввод параметров,
    выполнение, вывод результата."""
    print("Формирование отчёта о тратах по категории")
    print("-!" * 40)

    file_path = r"C:\Users\LM\PycharmProjects\PythonProject2\data\operations.xlsx"

    try:
        df = pd.read_excel(file_path)
        print(f"Данные загружены: {len(df)} записей")

        category = input("Категория для поиска: ").strip()
        if not category:
            print("Ошибка: категория не указана")
            return

        date_input = input(
            "Дата (YYYY-MM-DD или DD.MM.YYYY, пусто — сегодня): "
        ).strip()

        report = spending_by_category(
            df, category, date=date_input if date_input else None
        )

        if report.empty:
            print("Транзакции не найдены")
        else:
            print(f"Найдено: {len(report)} транзакций")
            print("\nПервые 5 записей:")
            print(report.head())

    except FileNotFoundError:
        print("Ошибка: файл не найден")
    except ValueError as e:
        print(f"Ошибка ввода: {e}")
    except Exception as e:
        print(f"Неожиданная ошибка: {e}")


if __name__ == "__main__":
    run_report()
