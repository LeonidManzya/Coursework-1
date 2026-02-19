import unittest
from unittest.mock import patch

import pandas as pd

from src.services import search_transactions


class TestSearchTransactions(unittest.TestCase):

    @patch(
        "pandas.read_excel",
        return_value=pd.DataFrame(
            {
                "Описание": ["Покупка в Магазине", "Обед в Кафе"],
                "Категория": ["Продукты", "Кафе"],
                "Сумма операции": [1500.0, 850.5],
                "Дата операции": ["01.02.2026 10:30", "02.02.2026 12:45"],
            }
        ),
    )
    def test_found_in_description(self, mock_read):
        result = search_transactions("Магазин")
        self.assertEqual(result["matched_count"], 1)
        self.assertIn("Магазин", result["results"][0]["Описание"])

    @patch(
        "pandas.read_excel",
        return_value=pd.DataFrame(
            {
                "Описание": ["Покупка в Магазине", "Обед в Кафе"],
                "Категория": ["Продукты", "Кафе"],
                "Сумма операции": [1500.0, 850.5],
                "Дата операции": ["01.02.2026 10:30", "02.02.2026 12:45"],
            }
        ),
    )
    def test_found_in_category(self, mock_read):
        result = search_transactions("Кафе")
        self.assertEqual(result["matched_count"], 1)
        self.assertEqual(result["results"][0]["Категория"], "Кафе")

    @patch(
        "pandas.read_excel",
        return_value=pd.DataFrame(
            {
                "Описание": ["Покупка в Магазине", "Обед в Кафе"],
                "Категория": ["Продукты", "Кафе"],
                "Сумма операции": [1500.0, 850.5],
                "Дата операции": ["01.02.2026 10:30", "02.02.2026 12:45"],
            }
        ),
    )
    def test_no_results(self, mock_read):
        result = search_transactions("Аптека")
        self.assertEqual(result, {"matched_count": 0, "results": []})

    @patch("pandas.read_excel", side_effect=FileNotFoundError)
    def test_file_not_found(self, mock_read):
        result = search_transactions("Тест")
        self.assertIn("error", result)
        self.assertIn("Файл не найден", result["error"])

    @patch("pandas.read_excel", return_value=pd.DataFrame())  # Пустой DataFrame
    def test_missing_columns(self, mock_read):
        result = search_transactions("Тест")
        self.assertIn("error", result)
        self.assertTrue("Описание" in result["error"] or "Категория" in result["error"])

    def test_empty_query(self):
        result = search_transactions("")
        self.assertEqual(result, {"matched_count": 0, "results": []})


if __name__ == "__main__":
    unittest.main()
