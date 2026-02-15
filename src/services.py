import json
import pandas as pd
from decouple import config

def load_transactions(file_path: str) -> list[dict] | dict:
    """Загружает транзакции из Excel. Возвращает список словарей или словарь с ошибкой."""
    try:
        df = pd.read_excel(file_path, engine='openpyxl')

        required_columns = ["Описание", "Категория"]
        for col in required_columns:
            if col not in df.columns:
                return {"error": f"Нет колонки '{col}' в файле"}

        date_cols = ["Дата операции", "Дата платежа"]
        for col in date_cols:
            if col in df.columns:
                df[col] = pd.to_datetime(
                    df[col],
                    dayfirst=True,
                    errors='coerce'
                ).dt.strftime("%Y-%m-%d %H:%M:%S")

        return df.to_dict("records")

    except FileNotFoundError:
        return {"error": "Файл не найден. Проверьте путь к файлу."}
    except Exception as e:
        return {"error": f"Ошибка при загрузке файла: {str(e)}"}


def search_transactions(transactions: list[dict], query: str) -> dict:
    """Ищет транзакции по запросу в полях «Описание» и «Категория»."""
    if not query or not query.strip():
        return {"matched_count": 0, "results": []}

    query_lower = query.strip().lower()
    results = []

    for transaction in transactions:
        description = str(transaction.get("Описание", "")).lower()
        category = str(transaction.get("Категория", "")).lower()

        if query_lower in description or query_lower in category:
            results.append(transaction)

    return {
        "matched_count": len(results),
        "results": results
    }

def main():

    file_path = config('EXCEL_PATH')

    transactions = load_transactions(file_path)
    if isinstance(transactions, dict) and "error" in transactions:
        print(f"Ошибка: {transactions['error']}")
        return

    query = input("Введите поисковый запрос: ").strip()
    if not query:
        print("Ошибка: запрос пуст!")
        return

    result = search_transactions(transactions, query)

    print("\nРезультат поиска:")
    print(json.dumps(result, ensure_ascii=False, indent=2))

    output_file = "search_result.json"
    try:
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\nРезультат сохранён в файл: {output_file}")
    except Exception as e:
        print(f"Ошибка при сохранении файла: {e}")

if __name__ == "__main__":
    main()