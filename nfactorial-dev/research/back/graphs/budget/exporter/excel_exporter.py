from .base_exporter import BaseExporter
from graphs.budget.budget_kit.transaction import Transaction
import xlsxwriter
import io

SHEET_NAME = "Транзакции"
INCOME_SECTION_TITLE = "<Доходы>"
EXPENSES_SECTION_TITLE = "<Расходы>"
SUMMARY_SECTION_TITLE = "<Итоги>"
SUMMARY_INCOME_SECTION_TITLE = "<Итоги по доходам>"
SUMMARY_EXPENSES_SECTION_TITLE = "<Итоги по расходам>"
SUMMARY_ENDING_BALANCE_SECTION_TITLE = "<Остаток на счету>"

TRANSACTION_START_ROW = 1
TRANSACTION_START_COLUMN = 1
TITLE_COLUMN_WIDTH = 30
DATE_COLUMN_WIDTH = 15

def column_to_string(column):
    return chr(ord('A') + column)

def diff_month(d1, d2):
    return (d1.year - d2.year) * 12 + d1.month - d2.month

class ExcelExporter(BaseExporter):
    def exportTransactions(self):
        output = io.BytesIO()
        self.workbook = xlsxwriter.Workbook(output, {"in_memory": True})
        self.add_formatters()

        worksheet = self.workbook.add_worksheet(SHEET_NAME)

        first_transaction_date = self.budget.get_first_transaction_date()
        last_transaction_date = self.budget.get_last_transaction_date()

        self.write_transaction_headers(worksheet, first_transaction_date, last_transaction_date)

        income = self.budget.get_income()
        last_row = self.write_transactions(worksheet, INCOME_SECTION_TITLE, TRANSACTION_START_ROW, first_transaction_date, last_transaction_date, income, reverse_sort=True)
        
        expenses = self.budget.get_expenses()
        last_row = self.write_transactions(worksheet, EXPENSES_SECTION_TITLE, last_row, first_transaction_date, last_transaction_date, expenses, reverse_sort=False)

        self.write_transactions_summary(worksheet, last_row, first_transaction_date, last_transaction_date, self.budget.get_starting_balance_amount())
        
        self.workbook.close()
        output.seek(0)
        return output.read()

    def add_formatters(self):
        self.date_header_formatter = self.workbook.add_format({"bg_color": "black", "font_color": "white"})
        self.section_header_formatter = self.workbook.add_format({"bg_color": "#4285f4", "font_color": "white"})
        self.summary_section_formatter = self.workbook.add_format({"bg_color": "#c9daf8"})
        self.summary_amount_formatter = self.workbook.add_format({"bold": True, "bg_color": "#c9daf8"})

    def write_transaction_headers(self, worksheet, first_transaction_date, last_transaction_date):
        worksheet.set_row(0, None, self.date_header_formatter)
        worksheet.set_column(0, 0, TITLE_COLUMN_WIDTH)
        worksheet.freeze_panes(1, 1)

        current_column = TRANSACTION_START_COLUMN
        periods = self.getPeriods()
        for period in periods:
            worksheet.write(0, current_column, "{} {}".format(self.getMonthName(period.month), period.year))
            worksheet.set_column(current_column, current_column, DATE_COLUMN_WIDTH)
            current_column += 1

        worksheet.write(0, current_column, SUMMARY_SECTION_TITLE)
        worksheet.set_column(current_column, current_column, DATE_COLUMN_WIDTH)

    def write_transactions(self, worksheet, section_title, row, first_transaction_date, last_transaction_date, transactions: list[Transaction], reverse_sort):
        worksheet.set_row(row, None, self.section_header_formatter)
        worksheet.write(row, 0, section_title)
        row += 1

        description_to_total_amount = self.getDescriptionToTotalAmount(transactions, reverse_sort)
        
        last_column = TRANSACTION_START_COLUMN + diff_month(last_transaction_date, first_transaction_date)
        summary_column = last_column + 1
        description_to_row = {}
        for description, total_amount in description_to_total_amount:
            description_to_row[description] = row
            worksheet.write(row, summary_column, '=sum({start_column}{row}:{end_column}{row})'.format(start_column=column_to_string(TRANSACTION_START_COLUMN), end_column=column_to_string(last_column), row=row + 1), self.summary_amount_formatter)
            row += 1
        
        cell_to_amount = {}
        for transaction in transactions:
            column = TRANSACTION_START_COLUMN + diff_month(transaction.get_date(), first_transaction_date)
            description = transaction.get_description(self.grouping)
            current_row = description_to_row[description]

            cell = "{}:{}".format(current_row, column)
            if (cell not in cell_to_amount):
                cell_to_amount[cell] = 0

            cell_to_amount[cell] += transaction.get_amount()
            worksheet.write(current_row, 0, description)
            worksheet.write(current_row, column, cell_to_amount[cell])

        return row
        
    def write_transactions_summary(self, worksheet, row, first_transaction_date, last_transaction_date, starting_balance_amount):
        income_row = row + 1
        expense_row = row + 2
        ending_balance_row = row + 3

        worksheet.set_row(row, None, self.section_header_formatter)
        worksheet.write(row, 0, SUMMARY_SECTION_TITLE)

        worksheet.set_row(income_row, None, self.summary_section_formatter)
        worksheet.write(income_row, 0, SUMMARY_INCOME_SECTION_TITLE)
        
        worksheet.set_row(expense_row, None, self.summary_section_formatter)
        worksheet.write(expense_row, 0, SUMMARY_EXPENSES_SECTION_TITLE)
        
        worksheet.set_row(ending_balance_row, None, self.summary_section_formatter)
        worksheet.write(ending_balance_row, 0, SUMMARY_ENDING_BALANCE_SECTION_TITLE)

        last_column = TRANSACTION_START_COLUMN + diff_month(last_transaction_date, first_transaction_date)
        summary_column = last_column + 1
        for column in range(TRANSACTION_START_COLUMN, summary_column):
            sum_column = column_to_string(column)
            worksheet.write(income_row, column, '=sum(indirect(address(match("{section_start_title}", $A$1:$A$10000, 0) + 1, column({sum_column}$1))&":"&address(match("{section_end_title}", $A$1:$A$1012, 0) - 1, column({sum_column}$1))))'.format(section_start_title=INCOME_SECTION_TITLE, section_end_title=EXPENSES_SECTION_TITLE, sum_column=sum_column))
            worksheet.write(expense_row, column, '=sum(indirect(address(match("{section_start_title}", $A$1:$A$10000, 0) + 1, column({sum_column}$1))&":"&address(match("{section_end_title}", $A$1:$A$1012, 0) - 1, column({sum_column}$1))))'.format(section_start_title=EXPENSES_SECTION_TITLE, section_end_title=SUMMARY_SECTION_TITLE, sum_column=sum_column))
            if (column == TRANSACTION_START_COLUMN):
                worksheet.write(ending_balance_row, column, '=value(sum({starting_balance_amount}, indirect(address(match("{summary_income_row_title}", $A$1:$A$10000, 0), column({sum_column}$1))), indirect(address(match("{summary_expenses_row_title}", $A$1:$A$10000, 0), column({sum_column}$1)))))'.format(starting_balance_amount=starting_balance_amount, summary_income_row_title=SUMMARY_INCOME_SECTION_TITLE, summary_expenses_row_title=SUMMARY_EXPENSES_SECTION_TITLE, sum_column=sum_column))
            else:
                worksheet.write(ending_balance_row, column, '=value(sum({previous_column}{current_row}, indirect(address(match("{summary_income_row_title}", $A$1:$A$10000, 0), column({sum_column}$1))), indirect(address(match("{summary_expenses_row_title}", $A$1:$A$10000, 0), column({sum_column}$1)))))'.format(summary_income_row_title=SUMMARY_INCOME_SECTION_TITLE, summary_expenses_row_title=SUMMARY_EXPENSES_SECTION_TITLE, sum_column=sum_column, previous_column=column_to_string(column - 1), current_row=ending_balance_row + 1))

        worksheet.write(income_row, summary_column, '=sum({start_column}{row}:{end_column}{row})'.format(start_column=column_to_string(TRANSACTION_START_COLUMN), end_column=column_to_string(last_column), row=income_row + 1), self.summary_amount_formatter)
        worksheet.write(expense_row, summary_column, '=sum({start_column}{row}:{end_column}{row})'.format(start_column=column_to_string(TRANSACTION_START_COLUMN), end_column=column_to_string(last_column), row=expense_row + 1), self.summary_amount_formatter)
        worksheet.write(ending_balance_row, summary_column, '={previous_column}{row}'.format(previous_column=column_to_string(summary_column - 1), row=ending_balance_row + 1), self.summary_amount_formatter)
