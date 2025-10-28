from .transaction import Transaction
from datetime import datetime
from .grouping import DefaultGrouping

class Budget:
    def __init__(self):
        self.income: list[Transaction] = []
        self.expenses: list[Transaction] = []
        self.first_transaction_date = datetime(3000, 1, 1)
        self.last_transaction_date = datetime(1900, 1, 1)
        self.starting_balance_amount: float = 0

    def add_transaction(self, transaction: Transaction):
        if (transaction.get_amount() > 0):
            self.income.append(transaction)
        else:
            self.expenses.append(transaction)
        self.first_transaction_date = min(self.first_transaction_date, transaction.get_date())
        self.last_transaction_date = max(self.last_transaction_date, transaction.get_date())

    def set_starting_balance(self, amount: float):
        self.starting_balance_amount = amount

    def get_income(self):
        return self.income

    def get_expenses(self):
        return self.expenses

    def get_first_transaction_date(self):
        return self.first_transaction_date
    
    def get_last_transaction_date(self):
        return self.last_transaction_date

    def get_starting_balance_amount(self):
        return self.starting_balance_amount

    def get_recommended_grouping_dictionary(self):
        result = {}
        grouping = DefaultGrouping()
        transactions = self.income + self.expenses
        for transaction in transactions:
            result[transaction.get_raw_description()] = transaction.get_description(grouping)
        return result

    def serialize(self):
        return {
            "income": [transaction.serialize() for transaction in self.income],
            "expenses": [transaction.serialize() for transaction in self.expenses],
            "first_transaction_date": self.first_transaction_date.strftime("%d.%m.%y"),
            "last_transaction_date": self.last_transaction_date.strftime("%d.%m.%y"),
            "starting_balance_amount": self.starting_balance_amount,
        }

    def deserialize(data):
        budget = Budget()
        budget.income = [Transaction.deserialize(transaction) for transaction in data["income"]]
        budget.expenses = [Transaction.deserialize(transaction) for transaction in data["expenses"]]
        budget.first_transaction_date = datetime.strptime(data["first_transaction_date"], "%d.%m.%y")
        budget.last_transaction_date = datetime.strptime(data["last_transaction_date"], "%d.%m.%y")
        budget.starting_balance_amount = data["starting_balance_amount"]
        return budget