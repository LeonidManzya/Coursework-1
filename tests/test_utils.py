import json

import pandas as pd
import pytest

from src.utils import main, read_operations_from_excel


def test_main_success(mocker):
    mock_data = pd.DataFrame(
        {
            "Номер карты": ["4111222233334444", "5555666677778888"],
            "Сумма операции": [1500.00, 850.50],
            "Описание": ["Магазин", "Кафе"],
            "Дата операции": ["01.02.2026 10:30", "02.02.2026 12:45"],
        }
    )
    mocker.patch("pandas.read_excel", return_value=mock_data)

    result_str = main("2026-02-03 14:00:00")
    result = json.loads(result_str)

    assert result["greeting"] == "Добрый день"
    assert len(result["cards"]) == 2
    assert any(c["last_4_digits"] == "4444" for c in result["cards"])
    assert any(c["last_4_digits"] == "8888" for c in result["cards"])
    assert len(result["top_transactions"]) == 2


def test_read_excel_file_not_found(mocker):
    mocker.patch("pandas.read_excel", side_effect=FileNotFoundError("Файл не найден"))

    with pytest.raises(FileNotFoundError) as excinfo:
        read_operations_from_excel()

    assert "Файл не найден" in str(excinfo.value)


def test_invalid_dates_filtered(mocker):
    mock_data = pd.DataFrame(
        {
            "Номер карты": ["4111222233334444", "5555666677778888"],
            "Сумма операции": [1000.00, 2000.00],
            "Описание": ["Тест1", "Тест2"],
            "Дата операции": ["01/13/2026 10:30", "01.02.2026 11:00"],
        }
    )
    mocker.patch("pandas.read_excel", return_value=mock_data)

    operations = read_operations_from_excel()

    assert len(operations) == 1
    assert operations[0]["date"].strftime("%Y-%m-%d") == "2026-02-01"
    assert operations[0]["amount"] == 2000.00


def test_empty_excel_file(mocker):
    mock_data = pd.DataFrame(
        columns=["Номер карты", "Сумма операции", "Описание", "Дата операции"]
    )
    mocker.patch("pandas.read_excel", return_value=mock_data)

    operations = read_operations_from_excel()
    assert len(operations) == 0
