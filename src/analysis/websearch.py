import os
from langchain_openai import ChatOpenAI
import google.generativeai as genai

from src.core.config import config
from src.base import Graph, Node
import re
from .models import RecentNews, SimilarCompany


class WebSearchNode(Node):
    node_name = "Doing websearch"

    def get_model(self):
        return ChatOpenAI(
            model='gpt-5',
            timeout=None,
            max_retries=0,
        )

    def get_similar_companies_from_gemini(self, input):
        """Find similar companies using Gemini with Google Search grounding"""
        try:
            model = genai.GenerativeModel('models/gemini-2.5-flash')

            prompt = f"""{GEMINI_SYSTEM_PROMPT}

Here is short summary of what company does:
{input}

Find similar companies. Use web search to find actual competitor information and recent funding data.

After the XML output, list all source URLs used."""

            response = model.generate_content(
                prompt,
                generation_config={'temperature': 0.3},
                request_options={"timeout": 180}
            )

            company_list = response.text
            self.log(company_list)

            # Extract URLs for citations
            url_pattern = re.compile(r'https?://[^\s<>"{}|\\^`\[\]]+')
            citations = list(set(url_pattern.findall(company_list)))[:10]

            # Parse companies from XML
            company_pattern = re.compile(r"<company>(.*?)</company>", re.DOTALL)
            name_pattern = re.compile(r"<name>(.*?)</name>")
            summary_pattern = re.compile(r"<info>(.*?)</info>")
            company_website_pattern = re.compile(r"<website>(.*?)</website>")

            companies = company_pattern.findall(company_list)

            parsed_data = []

            for company in companies:
                name_match = name_pattern.search(company)
                summary_match = summary_pattern.search(company)
                website_match = company_website_pattern.search(company)

                if not (name_match and summary_match and website_match):
                    continue

                name = name_match.group(1)
                summary = summary_match.group(1)
                company_website = website_match.group(1)

                # Find recent news using Gemini
                recent_news = self.find_recent_news(name, summary)
                self.log("Recent news:\n" + recent_news.__str__())

                similar_company = SimilarCompany(
                    name=name,
                    website=company_website,
                    info=summary,
                    recent_news=recent_news,
                )
                self.log("Similar Company log:\n" + similar_company.__str__())
                parsed_data.append(similar_company)

            return parsed_data, citations

        except Exception as e:
            self.log(f"Error finding similar companies with Gemini: {e}")
            return [], []

    def find_recent_news(self, company_name: str, summary: str):
        """Find recent news using Gemini with Google Search grounding"""
        try:
            model = genai.GenerativeModel('models/gemini-2.5-flash')

            prompt = f"""You are an agent to find recent news about specific companies.

Company: {company_name}
What they do: {summary}

Find the most recent news (last 6 months) about this company. Use web search to find actual news articles.

If you find news, format your response as:
<recent_news>
    <report>Brief description of news item 1 [1]</report>
    <report>Brief description of news item 2 [2]</report>
</recent_news>

If no recent news found, respond with:
<recent_news>
    <report>None</report>
</recent_news>

Maximum 5 news items. Include reference numbers [1], [2], etc.
After the XML, list all source URLs used."""

            response = model.generate_content(
                prompt,
                generation_config={'temperature': 0.3},
                request_options={"timeout": 180}
            )

            news_list = response.text

            # Extract reports and URLs
            report_pattern = re.compile(r"<report>(.*?)</report>")
            reports = report_pattern.findall(news_list)

            url_pattern = re.compile(r'https?://[^\s<>"{}|\\^`\[\]]+')
            urls = list(set(url_pattern.findall(news_list)))[:10]

            if len(reports) == 1 and "None" in reports[0]:
                return RecentNews(news=[], urls=[])

            return RecentNews(
                news=[r.strip() for r in reports],
                urls=urls,
            )

        except Exception as e:
            self.log(f"Error finding recent news with Gemini: {e}")
            return RecentNews(news=[], urls=[])

    def run(self, content: str):
        company_list, citations = self.get_similar_companies_from_gemini(content)
        return company_list, citations


GEMINI_SYSTEM_PROMPT = """
You are agent to find competitors of specific companies. You will be given name of the company and summary of what they do, your task is to find similar companies and their information. You must not include the company that you were given.
Include in the summary - How much money the company raised
If you don't have information in any field, fill that field with "None" value
You have to look for companies that are similar in investment terms, investment stage, founding year, industry, business model.

Maximum number of companies has to be less that 5!
Your output should look like:
<companies>
<company>
    <name>Company 1</name>
    <info>Short info of what company does, not more than 20 words. And some info about how much they raised. They have raised 30M$ in A series round.</info>
    <website>https://example.com</website>
</company>
<company>
    ...
</company>
</companies>
"""
