import json

import pandas as pd


def search_transactions(query: str) -> dict:
    """
    Ищет транзакции по запросу в полях «Описание» и «Категория».
    Возвращает словарь с результатами.
    """
    file_path = r"C:\Users\LM\PycharmProjects\PythonProject2\data\operations.xlsx"

    if not query or not query.strip():
        return {"matched_count": 0, "results": []}

    query_lower = query.strip().lower()

    try:
        df = pd.read_excel(file_path)

        if "Описание" not in df.columns:
            return {"error": "Нет колонки 'Описание' в файле"}
        if "Категория" not in df.columns:
            return {"error": "Нет колонки 'Категория' в файле"}

        mask = df["Описание"].astype(str).str.lower().str.contains(
            query_lower, na=False
        ) | df["Категория"].astype(str).str.lower().str.contains(query_lower, na=False)

        results_df = df[mask].copy()

        if results_df.empty:
            return {"matched_count": 0, "results": []}

        date_cols = ["Дата операции", "Дата платежа"]
        for col in date_cols:
            if col in results_df.columns:
                results_df[col] = pd.to_datetime(
                    results_df[col], dayfirst=True, errors="coerce"
                ).dt.strftime("%Y-%m-%d %H:%M:%S")

        results = results_df.to_dict("records")
        return {"matched_count": len(results), "results": results}

    except FileNotFoundError:
        return {"error": "Файл не найден"}

    except Exception as e:
        return {"error": f"Ошибка: {str(e)}"}


def main():
    print("Поиск транзакций в operations.xlsx")
    print("-" * 40)

    query = input("Введите поисковый запрос: ").strip()

    if not query:
        print("Ошибка: запрос пуст!")
        return

    result = search_transactions(query)

    print("\nРезультат поиска:")
    print(json.dumps(result, ensure_ascii=False, indent=2))

    output_file = "search_result.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\nРезультат сохранён в файл: {output_file}")


if __name__ == "__main__":
    main()
