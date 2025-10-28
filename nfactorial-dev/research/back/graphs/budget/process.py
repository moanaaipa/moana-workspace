import magic
import requests
from sqlalchemy import and_, func, select, update

from langchain_core.messages import HumanMessage
from langchain_openai import AzureChatOpenAI
from models import User, YoutubeVideo, Budget as BudgetModel, BankStatement
from sqlalchemy.orm import selectinload, joinedload
from models.mctube import YouTubeVideoStatus
from models.usage import Usage
from services.email_service import send_report_email, send_budget_email
from core.config import config
from graphs.base import Graph, Node
from openai import OpenAI
from core.posthog_log import posthog_log as posthog
from graphs.common.file_processing.parsers import PdfParser, PPTXParser, BankStatementParser
from models.pitch_file import ReportFile
import re
import json

from services.email_service import send_nuggets_email

from .budget_kit.budget import Budget
from .budget_kit.transaction import Transaction
from .budget_kit.categories import categories
from .budget_kit.grouping import DefaultGrouping, NoGrouping, Grouping, CustomGrouping
from .exporter.excel_exporter import ExcelExporter
from .exporter.json_exporter import JsonExporter
from pydantic import BaseModel, Field
from typing import List, Callable


class TransactionCategory(BaseModel):
    transaction: str = Field(..., description="Transaction description")
    category: str = Field(..., description="Category of transaction")

class TransactionCategoryList(BaseModel):
    transaction_category_list: List[TransactionCategory] = Field(..., description="List of transaction-category mappings")


class LLMGroupingNode(Node):

    node_name = "LLM Grouping"

    def map_transactions(self, transactions: List[str]) -> List[TransactionCategory]:
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
            temperature=0.0,
        )
        model = model.with_structured_output(TransactionCategoryList)
        result: TransactionCategoryList = model.invoke([HumanMessage(f"""
You are given a list of bank transaction descriptions. You need to categorize each transaction into one of the following categories.
<transactions>
{transactions}
</transactions>
<categories>
{categories}
</categories>
""")])
        return result.transaction_category_list

    def run(self, budget: Budget) -> Grouping:
        all_transactions = budget.get_income() + budget.get_expenses()
        transaction_to_dates = {}
        transaction_to_sum = {}
        for transaction in all_transactions:
            desc = transaction.get_raw_description()
            if desc not in transaction_to_dates:
                transaction_to_dates[desc] = []
                transaction_to_sum[desc] = 0
            transaction_to_dates[desc].append(transaction.get_date())
            transaction_to_sum[desc] += transaction.get_amount()

        unique_transactions = list(transaction_to_dates.keys())
        def count_unique_months(dates):
            unique_months = {(dt.year, dt.month) for dt in dates}
            return len(unique_months)
        filtered_transactions = [t for t in unique_transactions if count_unique_months(transaction_to_dates[t]) < 2 and transaction_to_sum[t] < 50000]

        chunk_size = 100
        query_chunks = [
            unique_transactions[i : i + chunk_size] for i in range(0, len(filtered_transactions), chunk_size)
        ]
        transaction_to_category = {}
        for chunk in query_chunks:
            mappings = self.map_transactions(chunk)
            for mapping in mappings:
                transaction_to_category[mapping.transaction] = mapping.category

        for desc, dates in transaction_to_dates.items():
            if desc not in transaction_to_category:
                transaction_to_category[desc] = desc

        return CustomGrouping(transaction_to_category)

class ProcessBankStatementNode(Node):

    node_name = "Processing a bank statement"

    def run(self, statement: BankStatement, on_process: Callable[[str], None]) -> tuple[float, List[Transaction]]:
        parser_statement, parser_transactions = BankStatementParser.get_content(statement.file_bytes, on_process)
        transactions = [Transaction(transaction.date, transaction.amount, transaction.description) for transaction in parser_transactions]
        return parser_statement.starting_balance, transactions


class InsightsNode(Node):

    node_name = "Extracting insights"

    def run(self, json_dict: dict) -> str:
        model = AzureChatOpenAI(
            azure_deployment="o1-preview",
            api_version="2023-08-01-preview",
            temperature=1,
        )
        return model.invoke([HumanMessage(f"""
I need you to analyze my bank statement data and provide meaningful financial insights. All transactions are in KZT. Please:

1. Income Analysis
   - Identify all sources of income (salary, investments, side gigs, etc.)
   - Calculate total monthly income and highlight any patterns or irregularities
   - Compare income across different months to identify trends
   - Note any seasonal variations in income

2. Expense Categorization
   - Group expenses into major categories:
     * Essential: Housing, utilities, groceries, healthcare
     * Lifestyle: Dining, entertainment, shopping
     * Transportation: Fuel, public transit, car maintenance
     * Financial: Debt payments, investments, insurance
   - Calculate percentage breakdown of spending across categories
   - Flag any unusual or one-time large expenses

3. Spending Patterns
   - Identify regular recurring expenses and their frequency
   - Highlight days/weeks with highest spending
   - Note any correlation between spending and specific events/dates
   - Compare weekday vs. weekend spending patterns

4. Financial Health Indicators
   - Calculate savings rate (income minus expenses)
   - Track balance trends over time
   - Identify potential areas for cost reduction
   - Flag any concerning patterns (e.g., frequent overdrafts, late fees)

5. Specific Metrics to Calculate
   - Average daily spending
   - Month-over-month expense growth rate
   - Fixed vs. variable expenses ratio
   - Discretionary spending as percentage of income

6. Actionable Insights
   - Suggest specific areas where expenses could be optimized
   - Identify subscription services that might be unused
   - Point out opportunities for better timing of large purchases
   - Recommend potential areas for increasing savings

7. Future Projections
   - Based on current patterns, project expected expenses for next 3 months
   - Identify upcoming major expenses based on historical patterns
   - Suggest optimal timing for large planned purchases

8. Comparative Analysis
   - Compare spending patterns to previous months/years
   - Highlight significant deviations from typical patterns
   - Note any improvement or deterioration in financial habits

Please present the findings in a clear, organized format with:
- Key findings summarized at the top
- Supporting data and calculations
- Specific actionable recommendations
- Visual representations where helpful
- Any concerning patterns that need immediate attention

For each insight, please explain:
1. What the data shows
2. Why it matters
3. What actions could be taken in response

Flag any unusual patterns that might indicate:
- Fraudulent activity
- Billing errors
- Missed opportunities for savings
- Unhealthy financial habits

Also, please note any limitations in the analysis due to:
- Missing or incomplete data
- Irregular transactions
- Unidentified merchants
- Cash transactions

<bank-statement-data>
{json_dict}
</bank-statement-data>
""")]).content



class ProcessBudget(Graph):

    node_name = "Process budget"
    graph_version = "budget"
    
    def update_usage(self, user_id: str):
        usage = self.db.execute(select(Usage).where(
            and_(
                Usage.user_id == user_id,
                Usage.is_active == True,
                func.json_extract_path_text(Usage.details, 'agent_type') == 'budget'
            )
        )).scalars().one()
        currently_created_budgets = usage.details.get('budgets_created', 0)
        usage.details['budgets_created'] = currently_created_budgets + 1
        self.db.execute(
            update(Usage)
            .where(Usage.id == usage.id)
            .values(details=usage.details)
        )
        self.db.commit()

    def run(self, budget_id: str, user_id: str):
        budget_model = self.db.execute(select(BudgetModel).options(selectinload(BudgetModel.bank_statements)).where(BudgetModel.id == budget_id)).scalars().one()

        def send_message(message):
            budget_model.status = message
            self.db.commit()

        budget = Budget()
        total_starting_balance: float = 0.0
        total_transactions_count: int = 0
        bank_statements = budget_model.bank_statements
        for idx, statement in enumerate(bank_statements):
            send_message(f"Reading bank statement {idx + 1}/{len(bank_statements)}")
            def on_process(current: int, total: int):
                send_message(f"Reading page {current}/{total} (statement {idx + 1}/{len(bank_statements)})")
            starting_balance, transactions = self.run_node(ProcessBankStatementNode, statement=statement, on_process=on_process)
            total_starting_balance += starting_balance
            for transaction in transactions:
                budget.add_transaction(transaction)
                total_transactions_count += 1

        send_message(f"Merging {total_transactions_count} transactions")
        
        budget.set_starting_balance(total_starting_balance)
        grouping = NoGrouping()
        # grouping = self.run_node(LLMGroupingNode, budget=budget)

        json_data = JsonExporter(budget, grouping).exportTransactions()
        excel_data = ExcelExporter(budget, grouping).exportTransactions()

        try:
            insights = self.run_node(InsightsNode, json_dict=json_data)
        except Exception as e:
            insights = None

        budget_model.insights = insights
        budget_model.report_json = json_data
        budget_model.report_bytes = excel_data
        send_message(f"Downloading the report")
        self.db.commit()

        if insights is not None:
            try:
                model = AzureChatOpenAI(
                    azure_deployment="gpt-4o",
                    api_version="2023-08-01-preview",
                    temperature=0.0,
                )
                insights = model.invoke([HumanMessage(f"""
Convert the following markdown text into html snippet inside div element.
Wrap your answer in ```html code block. For example:                                             
```html
<your html code goes here>
```
Here is the text:                                                  
{insights}
""")]).content
                insights = insights.split("```html")[1].split("```")[0].strip()
                self.update_usage(user_id)
                send_budget_email(budget_model, insights)
            except Exception as e:
                send_budget_email(budget_model, f"Analyzed {total_transactions_count} transactions")
        else:
            send_budget_email(budget_model, f"Analyzed {total_transactions_count} transactions")

