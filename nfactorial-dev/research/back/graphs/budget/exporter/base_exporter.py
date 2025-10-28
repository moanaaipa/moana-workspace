from graphs.budget.budget_kit.budget import Budget
from graphs.budget.budget_kit.transaction import Transaction
from graphs.budget.budget_kit.grouping import Grouping
from datetime import timedelta

class BaseExporter:
    def __init__(self, budget: Budget, grouping: Grouping):
        self.budget = budget
        self.grouping = grouping

    def exportTransactions(self):
        raise NotImplementedError

    def getMonthName(self, month: int):
        if (month == 1):
            return "Январь"
        elif (month == 2):
            return "Февраль"
        elif (month == 3):
            return "Март"
        elif (month == 4):
            return "Апрель"
        elif (month == 5):
            return "Май"
        elif (month == 6):
            return "Июнь"
        elif (month == 7):
            return "Июль"
        elif (month == 8):
            return "Август"
        elif (month == 9):
            return "Сентябрь"
        elif (month == 10):
            return "Октябрь"
        elif (month == 11):
            return "Ноябрь"
        elif (month == 12):
            return "Декабрь"
        raise Exception("Неизвестный месяц", 500)

    def getPeriods(self):
        periods = []
        current_date = self.budget.first_transaction_date
        while (current_date <= self.budget.last_transaction_date):
            if (current_date == self.budget.first_transaction_date or current_date.day == 1):
                periods.append(current_date)
            current_date += timedelta(days=1)
        return periods

    def getDescriptionToTotalAmount(self, transactions: list[Transaction], reverse_sort: bool):
        description_to_total_amount = {}
        for transaction in transactions:
            description = transaction.get_description(self.grouping)
            if (description not in description_to_total_amount):
                description_to_total_amount[description] = 0
            description_to_total_amount[description] += transaction.get_amount()
        return sorted(description_to_total_amount.items(), key=lambda item: item[1], reverse=reverse_sort)
