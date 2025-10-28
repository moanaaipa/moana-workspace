import json
import os
import random
import requests
import logging
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_DIR = "/home/effuone/Documents/Job/nfactorial/research/back/data"
COMPANIES_FOLDER = os.path.join(BASE_DIR, "companies")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

PROXIES = [
    "http://14aa1c01c6875:3dc707d6e0@146.19.171.247:12323",
    "http://14aa1c01c6875:3dc707d6e0@185.36.207.100:12323",
    "http://14aa1c01c6875:3dc707d6e0@109.176.31.116:12323",
    "http://14aa1c01c6875:3dc707d6e0@194.87.137.188:12323",
    "http://14aa1c01c6875:3dc707d6e0@37.252.28.117:12323"
]

def get_proxy():
    """Randomly selects a proxy from the proxy list."""
    return {"http": random.choice(PROXIES), "https": random.choice(PROXIES)}

def fetch_with_proxy(url):
    """
    Fetches the given URL using a proxy from the pool.

    :param url: The URL to fetch
    :return: Response text if successful, None otherwise
    """
    proxy = get_proxy()
    try:
        response = requests.get(url, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3'
        }, proxies=proxy, timeout=10)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        logging.error(f"Request failed with proxy {proxy['http']}: {e}")
        return None
    
def save_to_file(stock, data):
    """Saves the given data to a JSON file inside the companies folder."""
    file_path = os.path.join(COMPANIES_FOLDER, f"{stock}.json")
    try:
        with open(file_path, "w") as json_file:
            json.dump(data, json_file, indent=4)
        logging.info(f"Data for {stock} saved to {file_path}")
    except Exception as e:
        logging.error(f"Failed to save data for {stock}: {e}")

def fetch_income(stock, quarters=['Q1 2024', 'Q2 2024', 'Q3 2024', 'Q4 2024']):
    try: 
        income_page_url = f'https://stockanalysis.com/stocks/{stock}/financials/?p=quarterly'
        response_text = fetch_with_proxy(income_page_url)
        if not response_text:
            return {}

        soup = BeautifulSoup(response_text, "html.parser")
        table_wrap = soup.find("div", {"id": "main-table-wrap"})
        data = {}
        if table_wrap:
            table = table_wrap.find("table")
            if table:
                headers = [header.text.strip() for header in table.find_all("th")[1:]]
                for row in table.find_all("tr")[1:]:
                    cells = row.find_all("td")
                    if cells:
                        row_label = cells[0].text.strip()
                        values = [cell.text.strip() for cell in cells[1:]]
                        data[row_label] = dict(zip(headers, values))

        # Refactor the output structure
        refactored_data = {q: {} for q in quarters}
        for row, values in data.items():
            for quarter in quarters:
                if quarter in values:
                    refactored_data[quarter][row] = values[quarter]

        return refactored_data
    except Exception as e:
        logging.error(f"Error fetching income data for {stock}: {e}")
        return {}

def fetch_balance(stock, quarters=['Q1 2024', 'Q2 2024', 'Q3 2024', 'Q4 2024']):
    try:
        balance_page_url = f'https://stockanalysis.com/stocks/{stock}/financials/balance-sheet/?p=quarterly'
        response_text = fetch_with_proxy(balance_page_url)
        if not response_text:
            return {}

        soup = BeautifulSoup(response_text, "html.parser")
        table_wrap = soup.find("div", {"id": "main-table-wrap"})
        data = {}
        if table_wrap:
            table = table_wrap.find("table")
            if table:
                headers = [header.text.strip() for header in table.find_all("th")[1:]]
                for row in table.find_all("tr")[1:]:
                    cells = row.find_all("td")
                    if cells:
                        row_label = cells[0].text.strip()
                        values = [cell.text.strip() for cell in cells[1:]]
                        data[row_label] = dict(zip(headers, values))

        # Refactor the output structure
        refactored_data = {q: {} for q in quarters}
        for row, values in data.items():
            for quarter in quarters:
                if quarter in values:
                    refactored_data[quarter][row] = values[quarter]

        return refactored_data
    except Exception as e:
        logging.error(f"Error fetching balance sheet data for {stock}: {e}")
        return {}

def fetch_cashflow(stock, quarters=['Q1 2024', 'Q2 2024', 'Q3 2024', 'Q4 2024']):
    try:
        cashflow_page_url = f'https://stockanalysis.com/stocks/{stock}/financials/cash-flow-statement/?p=quarterly'
        response_text = fetch_with_proxy(cashflow_page_url)
        if not response_text:
            return {}

        soup = BeautifulSoup(response_text, "html.parser")
        table_wrap = soup.find("div", {"id": "main-table-wrap"})
        
        data = {}
        if table_wrap:
            table = table_wrap.find("table")
            if table:
                headers = [header.text.strip() for header in table.find_all("th")[1:]]
                for row in table.find_all("tr")[1:]:
                    cells = row.find_all("td")
                    if cells:
                        row_label = cells[0].text.strip()
                        values = [cell.text.strip() for cell in cells[1:]]
                        data[row_label] = dict(zip(headers, values))
        
        refactored_data = {q: {} for q in quarters}
        for row, values in data.items():
            for quarter in quarters:
                if quarter in values:
                    refactored_data[quarter][row] = values[quarter]
        
        return refactored_data
    
    except Exception as e:
        logging.error(f"Error fetching cash flow data for {stock}: {e}")
        return {}

def fetch_ratios(stock, quarters=['Q1 2024', 'Q2 2024', 'Q3 2024', 'Q4 2024']):
    try:
        ratios_page_url = f'https://stockanalysis.com/stocks/{stock}/financials/ratios/?p=quarterly'
        response_text = fetch_with_proxy(ratios_page_url)
        if not response_text:
            return {}

        soup = BeautifulSoup(response_text, "html.parser")
        table_wrap = soup.find("div", {"id": "main-table-wrap"})
        
        data = {}
        if table_wrap:
            table = table_wrap.find("table")
            if table:
                headers = [header.text.strip() for header in table.find_all("th")[1:]]
                for row in table.find_all("tr")[1:]:
                    cells = row.find_all("td")
                    if cells:
                        row_label = cells[0].text.strip()
                        values = [cell.text.strip() for cell in cells[1:]]
                        data[row_label] = dict(zip(headers, values))
        
        refactored_data = {q: {} for q in quarters}
        for row, values in data.items():
            for quarter in quarters:
                if quarter in values:
                    refactored_data[quarter][row] = values[quarter]
        
        return refactored_data
    
    except Exception as e:
        logging.error(f"Error fetching ratios data for {stock}: {e}")
        return {}

def fetch_company_details(stock):
    try:
        company_page_url = f'https://stockanalysis.com/stocks/{stock}/company/'
        response_text = fetch_with_proxy(company_page_url)
        if not response_text:
            return {}

        soup = BeautifulSoup(response_text, "html.parser")
        main_content = soup.find("main", {"id": "main"})
        
        if not main_content:
            logging.error("Failed to find the main content.")
            return {}
        
        # Extract the company description
        description_section = main_content.find("div", class_="lg:float-left lg:w-[calc(100%-336px-40px)]")
        if description_section:
            company_description_el = description_section.find("h1", string="Company Description")
            company_description_div = company_description_el.find_next("div", class_="mb-5 text-base md:text-lg [&>p]:mb-5") if company_description_el else None
            paragraphs = company_description_div.find_all("p") if company_description_div else []
            company_description = " ".join(p.text.strip() for p in paragraphs)
        else:
            company_description = "N/A"
        
        # Extract company name from the specified element
        company_name_el = soup.find("div", class_="text-center text-2xl font-semibold")
        company_name = company_name_el.text.strip() if company_name_el else "N/A"
        
        # Extract contact details
        contact_details = {}
        contact_section = main_content.find("h2", string="Contact Details")
        if contact_section:
            contact_table = contact_section.find_next("table")
            if contact_table:
                contact_rows = contact_table.find_all("tr")
                for row in contact_rows:
                    cells = row.find_all("td")
                    if len(cells) == 2:
                        key = cells[0].text.strip()
                        value = cells[1].text.strip()
                        contact_details[key] = value

        return {
            "Company Name": company_name,
            "Description": company_description,
            "Contact Details": contact_details
        }
    
    except Exception as e:
        logging.error(f"Error fetching company details for {stock}: {e}")
        return {}
    
def fetch_stock_data(stock, quarters=['Q1 2024', 'Q2 2024', 'Q3 2024', 'Q4 2024']):
    company_data = fetch_company_details(stock)
    income_data = fetch_income(stock, quarters)
    balance_data = fetch_balance(stock, quarters)
    cashflow_data = fetch_cashflow(stock, quarters)
    ratios_data = fetch_ratios(stock, quarters)
    logging.info(f"Fetched data for {stock}")
    return {
        "Company": company_data,
        "Income": income_data,
        "Balance Sheet": balance_data,
        "Cash Flow": cashflow_data,
        "Ratios": ratios_data
    }
    
def main():
    try:
        with open(os.path.join(BASE_DIR, "500.json"), "r") as file:
            companies = json.load(file)

        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(fetch_stock_data, stock.lower()): stock for stock in companies.keys()}

            for future in as_completed(futures):
                stock = futures[future]
                try:
                    result = future.result()
                    if result:
                        save_to_file(stock.lower(), result)
                except Exception as e:
                    logging.error(f"Error processing stock {stock}: {e}")

    except FileNotFoundError as e:
        logging.error(f"500.json file not found: {e}")
    except Exception as e:
        logging.error(f"An error occurred: {e}")


if __name__ == "__main__":
    main()