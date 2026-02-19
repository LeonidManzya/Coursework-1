from datetime import datetime

import pandas as pd
import pytest

from src.reports import spending_by_category


def test_normal_filter():
    """Обычная фильтрация: категория + дата."""
    df = pd.DataFrame(
        {
            "Категория": ["Супермаркеты", "Супермаркеты", "Рестораны"],
            "Дата операции": ["2023-10-01", "2023-12-10", "2023-11-05"],
            "Сумма операции": [100, 150, 200],
        }
    )
    df["Дата операции"] = pd.to_datetime(df["Дата операции"])

    result = spending_by_category(df, "Супермаркеты", "2023-12-31")

    assert len(result) == 1
    assert all(result["Категория"] == "Супермаркеты")
    assert result["Дата операции"].min() >= datetime(2023, 10, 1)
    assert result["Дата операции"].max() <= datetime(2023, 12, 31)


def test_empty_input():
    """Пустой DataFrame → пустой результат."""
    empty_df = pd.DataFrame(columns=["Категория", "Дата операции", "Сумма операции"])
    result = spending_by_category(empty_df, "Супермаркеты", "2023-12-31")
    assert result.empty


def test_invalid_date():
    """Неверный формат даты → ValueError."""
    df = pd.DataFrame({"Категория": ["Супермаркеты"], "Дата операции": ["2023-01-01"]})
    with pytest.raises(ValueError, match="Неверный формат даты"):
        spending_by_category(df, "Супермаркеты", "неверно")


def test_no_category():
    """Категория не найдена → пустой результат."""
    df = pd.DataFrame({"Категория": ["Рестораны"], "Дата операции": ["2023-12-01"]})
    result = spending_by_category(df, "Супермаркеты", "2023-12-31")
    assert result.empty
