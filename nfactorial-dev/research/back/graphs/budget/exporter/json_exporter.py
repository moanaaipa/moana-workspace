from graphs.budget.budget_kit.transaction import Transaction
from .base_exporter import BaseExporter
import json
from datetime import datetime

class JsonExporter(BaseExporter):
    def exportTransactions(self):
        result = {
            "periods": [
                {
                    "title": self.getMonthName(period.month),
                    "subtitle": str(period.year),
                    "income": self.getTransformedTransactions(self.budget.income,reverse_sort=True, date=period),
                    "expenses": self.getTransformedTransactions(self.budget.expenses, reverse_sort=False, date=period),
                    "summary": self.getSummary(period),
                }
                for period in self.getPeriods()
            ],
            "total": {
                "title": "Итого",
                "subtitle": "{} - {}".format(self.formatDate(self.budget.first_transaction_date), self.formatDate(self.budget.last_transaction_date)),
                "income": self.getTransformedTransactions(self.budget.income, reverse_sort=True),
                "expenses": self.getTransformedTransactions(self.budget.expenses, reverse_sort=False),
                "summary": self.getSummary(),
            },
        }

        return result

    def formatDate(self, date):
        return "{} {} {}".format(date.day, self.getMonthName(date.month), date.year)

    def isSamePeriod(self, date1: datetime, date2: datetime):
        return date1.month == date2.month and date1.year == date2.year

    def getTransformedTransactions(self, transactions: list[Transaction], reverse_sort: bool, date: datetime=None):
        filtered_transactions = filter(lambda transaction: date is None or self.isSamePeriod(date, transaction.get_date()), transactions)
        description_to_total_amount = self.getDescriptionToTotalAmount(filtered_transactions, reverse_sort)
        return [{"name": description, "amount": total_amount} for description, total_amount in description_to_total_amount]
    
    def getSummary(self, date: datetime=None):
        income_summary = 0
        expenses_summary = 0
        ending_balance_summary = self.budget.starting_balance_amount

        for transaction in self.budget.income + self.budget.expenses:
            if (date is None or self.isSamePeriod(date, transaction.get_date())):
                if (transaction.get_amount() > 0):
                    income_summary += transaction.get_amount()
                else:
                    expenses_summary += transaction.get_amount()

            if (date is None or transaction.get_date() < date or self.isSamePeriod(date, transaction.get_date())):
                ending_balance_summary += transaction.get_amount()        

        return [
            {
                "name": "Итоги по доходам", 
                "amount": income_summary
            },
            {
                "name": "Итоги по расходам", 
                "amount": expenses_summary
            },
            {
                "name": "Остаток на счету", 
                "amount": ending_balance_summary
            }
        ]
