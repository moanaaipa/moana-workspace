import os

from langchain_community.chat_models import ChatPerplexity
from langchain_openai import AzureChatOpenAI
import requests
from core.config import config
from graphs.base import Graph, Node
import re
from tavily import TavilyClient
from .models import RecentNews, SimilarCompany


class WebSearchNode(Node):
    node_name = "Doing websearch"

    def get_model(self):
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model='gpt-5',
            timeout=None,
            max_retries=0,
        )


    def get_pplx_model(self):
        return ChatPerplexity(
            temperature=0, pplx_api_key=config.PPLX_API_KEY, model="sonar-pro"
        )


    url = 'https://api.perplexity.ai/chat/completions'
    headers = {
        'Authorization': f'Bearer {config.PPLX_API_KEY}',
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }

    def get_similar_companies_from_perplexity_response(self, input):
        # TODO USE LANGCHAIN MODEL
        # pplx = self.get_pplx_model()
        # messages = [SystemMessage(PPLX_SYSTEM_PROMPT),HumanMessage('Here is short summary of what company does:\n' + input + '\nFind similar companies')]
        # response = pplx.invoke(messages)
        # self.log(response.content)
        # self.log(response.citations)
        # self.log(response)

        payload = {
            'model': 'sonar-pro',
            'messages': [
                {'role': 'system', 'content': PPLX_SYSTEM_PROMPT},
                {'role': 'user',
                 'content': f'Here is short summary of what company does:\n{input}\nFind similar companies'}
            ]
        }

        response = requests.post(self.url, headers=self.headers, json=payload)
        self.log(f"Perplexity main request code :{response.status_code}")
        if response.status_code == 200:
            data = response.json()
            company_list = data['choices'][0]['message']['content']
            self.log(company_list)
            citations = data['citations']
            company_pattern = re.compile(r"<company>(.*?)</company>", re.DOTALL)
            name_pattern = re.compile(r"<name>(.*?)</name>")
            summary_pattern = re.compile(r"<info>(.*?)</info>")
            company_website_pattern = re.compile(r"<website>(.*?)</website>")
            # raised_pattern = re.compile(r"<company_raised>(.*?)</company_raised>")

            companies = company_pattern.findall(company_list)

            parsed_data = []

            for company in companies:
                name = name_pattern.search(company).group(1)
                summary = summary_pattern.search(company).group(1)
                company_website = company_website_pattern.search(company).group(1)
                # raised = raised_pattern.search(company).group(1)

                # Perplexity News
                recent_news = self.find_recent_news(name, summary)
                self.log("Recent news:\n" + recent_news.__str__())
                # Returns list of news and list of citations

                # #Tavily News
                # reports = find_recent_news_using_tavily(name)
                # recent_news = []
                # for report in reports:
                #     if report['score'] >= 0.75:
                #         recent_news.append(report)
                # if len(recent_news) == 0:
                #     recent_news = None
                # Returns list of news object
                similar_company = SimilarCompany(
                    name=name,
                    website=company_website,
                    info=summary,
                    recent_news=recent_news,
                )
                self.log("Similar Company log:\n" +similar_company.__str__())
                parsed_data.append(similar_company)
            # print(company_list)
            # for i in parsed_data:
            #     print(i)
            return parsed_data, citations

        else:
            return [], []

    def find_recent_news_using_tavily(self, name):
        client = TavilyClient(api_key=config.TAVILY_API_KEY)

        response = client.search(f"What are recent news about this startup:{name}.")
        return response['results']

    def find_recent_news(self,company_name: str, summary: str):
        payload = {
            'model': 'sonar-pro',
            'messages': [
                {'role': 'system', 'content': """
    You are agent to find recent news of specific companies.You will be given name of the company and short summary of what they do, your task is to recent news about company.
    If you didn't find recent news fill this field in this format:
    <recent_news>
        <report>None</report>
    </recent_news>
    If you didn't find news you can just create one field with report and fill it with "None" value

    Maximum number of recent news has to be less that 5!
    Your output should look like:
    <recent_news>
        <report>The company A has announced .....[1]</report>
        <report>The CEO of company A has been ....[2][3]</report>
        ...
    </recent_news>
            """},
                {'role': 'user',
                 'content': f'Company is {company_name}\nHere is short summary of what company does:\n' + summary + '\nFind recent news'}
            ]
        }

        response = requests.post(self.url, headers=self.headers, json=payload)

        if response.status_code == 200:
            data = response.json()
            news_list = data['choices'][0]['message']['content']

            citations = data['citations']
            report_pattern = re.compile(r"<report>(.*?)</report>")
            reports = report_pattern.findall(news_list)
            if len(reports) == 1 and reports[0] == "None":
                recent_news = RecentNews(
                    news=[],
                    urls=[],
                )
            recent_news = RecentNews(
                news=reports,
                urls=citations,
            )
            return recent_news
        else:
            recent_news = RecentNews(
                news=[],
                urls=[],
            )
            return recent_news

    def run(self, content: str):
        company_list, citations = self.get_similar_companies_from_perplexity_response(content)
        # self.log("Company list\n"+ )
        # self.log(citations)
        return company_list, citations


PPLX_SYSTEM_PROMPT = """
You are agent to find competitors of specific companies.You will be given name of the company and summary of what they do, your task is to find similar companies and their information .You must not include the company that you were given.
Include in the summary - How much money the company raised
If you don't have information in any field, fill that field with "None" value
You have to look for companies that are similar in investment terms, investment stage, founding year, industry, business model.

Maximum number of companies has to be less that 5!
Your output should look like:
<companies>
<company>
    <name>Company 1</name>
    <info>Short info of what company does, not more than 20 words.And some infor about how much they raised.They have raised 30M$ in A series round.</info>
    <website>https://example.com</websiite>
</company>
<company>
    ...
</company>
</companies>
"""

PPLX_NEWS_PROMPT = """
You are agent to find recent news of specific companies.You will be given name of the company and short summary of what they do, your task is to recent news about company.
If you didn't find recent news fill this field in this format:
<recent_news>
    <report>None</report>
</recent_news>
If you didn't find news you can just create one field with report and fill it with "None" value

Maximum number of recent news has to be less that 5!
Your output should look like:
<recent_news>
    <report>The company A has announced .....</report>
    <report>The CEO of company A has been ....</report>
    ...
</recent_news>
"""