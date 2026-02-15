from datetime import datetime
import views
import services
import reports



def run_financial_dashboard():
    """
    Последовательно запускает все ключевые процессы проекта:"""

    try:
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        result = views.main(current_time)
        print(result)
    except Exception as e:
        print(f"Ошибка при выполнении основного отчёта: {str(e)}\n")


    try:
        services.main()
    except Exception as e:
        print(f"Ошибка при поиске транзакций: {str(e)}\n")

    try:
        reports.run_report()
        print("Отчёт по категории завершён успешно.\n")
    except Exception as e:
        print(f"Ошибка при формировании отчёта по категории: {str(e)}\n")




if __name__ == "__main__":
    run_financial_dashboard()