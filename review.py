import os
import re

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import AzureChatOpenAI, ChatOpenAI
import magic
import requests
from numpy.lib.utils import source

from core.config import config
from graphs.base import Graph, Node
from models.agent import Status, AgentType
from openai import OpenAI
from core.posthog_log import posthog_log as posthog
from graphs.common.file_processing.parsers import PdfParser, PPTXParser
from .bill_g_analysis import Bill_G_AnalysisNode
from .desicion_tree import DecisionTreeNode
from .models import *
from pydantic import BaseModel, Field
from typing import List, Optional

from .team import ReviewTeamNode
from .websearch import WebSearchNode
from .yc_analysis import YCAnalyzingNode, PitchDeckEvaluation
from .yc_applicant_qa import PitchDeckAnswers, YCQnANode


class CompanyAnalysisSmartResponse(BaseModel):
    recommendation: str = Field(
        ...,
        description=(
            "How much to invest, at what valuation and why. Or why not to invest. Keep your answer in one paragraph."
        )
    )

    pre_parade: str = Field(
        ...,
        description=(
            "Pre-Parade Analysis. "
            "1.	Reasons for Success: Identify and elaborate on the key factors that will contribute to the company’s success if it achieves its goals. Consider aspects such as market opportunities, unique advantages, team expertise, and innovative products or services. "
            "2.	Tailwinds: List external and internal forces that could accelerate the company’s growth and success (e.g., market trends, favorable regulations, technological advancements, etc.). "
        )
    )

    pre_mortem: str = Field(
        ...,
        description=(
            "Pre-Mortem Analysis. "
            "1.	Reasons for Failure: Identify and elaborate on the key factors that could lead to the company’s failure. Consider risks such as market challenges, operational weaknesses, competition, or strategic missteps. "
            "2.	Risks: Provide a list of potential risks that could hinder the company’s progress or threaten its viability (e.g., lack of funding, regulatory hurdles, poor product-market fit, etc.). "
        )
    )

    investment_multiplier: str = Field(..., description="Calculate potential investment multiplier based on the analysis. Keep your answer in one paragraph.")

    defensibility_analysis: str = Field(
        ...,
        description=(
            "Evaluate the startup's competitive moat. Consider intellectual property, market position, unique "
            "technology, and barriers to entry. Keep your answer in one paragraph."
        )
    )

    timing: str = Field(
        ...,
        description=(
            "Is this the right time to invest. Why? Keep your answer in one paragraph."
        )
    )


class CompanyAnalysisQuickResponse(BaseModel):
    company_name: str = Field(..., description="Name of the company")

    tagline: str = Field(..., description="One liner tagline of the company. Short, precise and to the point")

    founding_year: str = Field(..., description="Year when the company was founded. If it is not specified, put the current year.")

    basics: Basics = Field(..., description="Basic information from the pitch deck")

    problem: str = Field(..., description="Description of the problem the company is trying to solve. Keep you answer in one paragraph.")

    solution: str = Field(..., description="Explanation of how the company addresses the problem. Keep you answer in one paragraph.")

    traction: str = Field(
        ...,
        description=(
            "Does company have traction? Yes or no. Why?"
        )
    )

    terms: str = Field(
        ...,
        description=(
            "Summarise proposed investment terms. Keep your answer in one sentence."
        )
    )

class ReviewDeckNode(Node):

    node_name = "Reviewing pitch deck"

    def get_quick_model(self):
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model='gpt-5',
            timeout=None,
            max_retries=0,
        )

    def find_recent_news(self, company_name: str, summary: str):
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
                 'content': f'Company is {company_name}\nHere is short summary of what company does:\n' + summary + '\nFind recent news about this company'}
            ]
        }
        url = 'https://api.perplexity.ai/chat/completions'
        headers = {
            'Authorization': f'Bearer {config.PPLX_API_KEY}',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        response = requests.post(url, headers=headers, json=payload)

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

    def get_smart_model(self):

        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model='gpt-5',
            timeout=None,
            max_retries=0,
        )

    def check_if_marketplace(self, problem):
        llm = self.get_quick_model()

        class MarketplaceCheck(BaseModel):
            is_marketplace: bool = Field(..., description="Bool variable if given startup any sort of marketplace or not")
            reasoning: str = Field(...,description="Reasoning whether given company marketplace or not")
        llm = llm.with_structured_output(MarketplaceCheck)
        message = f"""
You task to answer whether given company is marketplace or not
Here is the problem that company trying to solve.
{problem}
You should reply that given company is marketplace only if you are 100 percent sure, if it company is indirectly connected with marketplace but not marketplace itself - you have to reply that it is not marketplace"  
"""
        response: MarketplaceCheck = llm.invoke([SystemMessage(message)])
        return response.is_marketplace

    def find_market_size(self, summary: str):
        payload = {
            'model': 'sonar-pro',
            'messages': [
                {
                    'role': 'system',
                    'content': MARKET_SIZE_SYSTEM_PROMPT
                },
                {
                    'role': 'user',
                    'content': f'Here is a problem of what the company trying to solve:\n{summary}\nFind the TAM, SAM, and SOM for this company.'
                }
            ]
        }

        url = 'https://api.perplexity.ai/chat/completions'
        headers = {
            'Authorization': f'Bearer {config.PPLX_API_KEY}',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        response = requests.post(url, headers=headers, json=payload)

        if response.status_code == 200:
            data = response.json()
            market_size_content = data['choices'][0]['message']['content']
            citations = data['citations']

            # Regular expressions to extract TAM, SAM, SOM
            TAM_pattern = re.compile(r"<TAM>(.*?)</TAM>", re.DOTALL)
            SAM_pattern = re.compile(r"<SAM>(.*?)</SAM>", re.DOTALL)
            SOM_pattern = re.compile(r"<SOM>(.*?)</SOM>", re.DOTALL)

            TAM_match = TAM_pattern.search(market_size_content)
            SAM_match = SAM_pattern.search(market_size_content)
            SOM_match = SOM_pattern.search(market_size_content)

            TAM = TAM_match.group(1).strip() if TAM_match else "None"
            SAM = SAM_match.group(1).strip() if SAM_match else "None"
            SOM = SOM_match.group(1).strip() if SOM_match else "None"

            # Transform citations into Source objects
            sources = []
            for item in citations:
                name = re.sub(r'https?://(www\.)?', '', item).split('/')[0]
                sources.append(Source(name=name, url=item))

            market_size = MarketSize(
                TAM=TAM,
                SAM=SAM,
                SOM=SOM,
                sources=sources
            )
            return market_size
        else:
            return MarketSize(
                TAM="None",
                SAM="None",
                SOM="None",
                sources=[]
            )


    def run(self, content: str) -> CompanyAnalysis:
        review = ""
        llm = self.get_quick_model()

        self.log("Started doing initial analysis")

        messages = [SystemMessage(QUICK_SYSTEM_PROMPT), HumanMessage(content)]
        llm = llm.with_structured_output(CompanyAnalysisQuickResponse)

        try:
            quick_structured_response: CompanyAnalysisQuickResponse = llm.invoke(messages)
        except:
            quick_structured_response: CompanyAnalysisQuickResponse = llm.invoke(messages)
        review += f"Quick Analysis: \n{quick_structured_response.model_dump()}\n\n"

        o1 = self.get_smart_model()
        messages = [HumanMessage(SMART_PROMPT), HumanMessage(content)]
        smart_response = (o1.invoke(messages)).content

        filterer = self.get_quick_model()
        filterer = filterer.with_structured_output(CompanyAnalysisSmartResponse)
        messages_for_filterer = [SystemMessage(FILTERER_PROMPT), HumanMessage(smart_response)]
        try:
            smart_structured_response: CompanyAnalysisSmartResponse = filterer.invoke(messages_for_filterer)
        except:
            smart_structured_response: CompanyAnalysisSmartResponse = filterer.invoke(messages_for_filterer)
        review += f"Smart Analysis: \n{smart_structured_response.model_dump()}\n\n"
        market = self.find_market_size(quick_structured_response.problem)
        team_review = self.run_node(ReviewTeamNode, content)
        self.log(quick_structured_response.company_name)
        recent_news: RecentNews = self.find_recent_news(quick_structured_response.company_name,quick_structured_response.problem)
        yc_analysis: PitchDeckEvaluation = self.run_node(YCAnalyzingNode, content)

        yc_qa: PitchDeckAnswers = self.run_node(YCQnANode, content)
        decision_tree, tree_reasoning = self.run_node(DecisionTreeNode, content)
        company_list, citations = self.run_node(WebSearchNode, quick_structured_response.model_dump())
        # print(company_list)


        # review += f"Similar Companies: \n{company_list}\n\n"

        # Company list structure:
        # [{
        #     "name": name,
        #     "summary": summary,
        #     "company_website": company_website,
        #     "company_raised": raised,
        #     "recent_news": recent_news -
        # }]

        is_marketplace = self.check_if_marketplace(quick_structured_response.problem)
        if is_marketplace:
            Bill_G_Analysis, Bill_G_score = self.run_node(Bill_G_AnalysisNode, content)
        else:
            Bill_G_Analysis = []
            Bill_G_score = 0

        return CompanyAnalysis(
            company_name=quick_structured_response.company_name,
            tagline=quick_structured_response.tagline,
            recommendation=smart_structured_response.recommendation,
            bill_gurley_analysis=Bill_G_Analysis,
            bill_gurley_score=Bill_G_score,
            pre_parade=smart_structured_response.pre_parade,
            pre_mortem=smart_structured_response.pre_mortem,
            basics=quick_structured_response.basics,
            team=team_review,
            problem=quick_structured_response.problem,
            solution=quick_structured_response.solution,
            traction=quick_structured_response.traction,
            investment_multiplier=smart_structured_response.investment_multiplier,
            market=market,
            similar_companies=company_list,
            recent_news=recent_news,
            pitch_deck_quality=yc_analysis,
            pitch_deck_qa=yc_qa,
            decision_tree=decision_tree,
            tree_reasoning=tree_reasoning,
            defensibility_analysis=smart_structured_response.defensibility_analysis,
            timing=smart_structured_response.timing,
            terms=quick_structured_response.terms,
        )

QUICK_SYSTEM_PROMPT = """
As an AI agent, you will receive information about a company, including their pitch deck and any accompanying text materials. Your task is to analyze the company based on the criteria outlined below and produce a comprehensive report.

company_name: Name of the company
tagline: One liner tagline of the company. Short, precise and to the point.
Here are the guideline how to create good tagline
Describe in simple terms a major product feature that either or both:
a) solves the biggest pain point for your customer
b) makes you the most different from your closest competitor
Examples:
https://heapanalytics.com: Automatically track all website and app user actions - no coding required
https://mailchimp.com/: Easiest to use email marketing platform
https://www.pipedrive.com/: Drag and drop interface CRM - view all deals by type at a glance
https://www.getrevue.co - Effortlessly send a weekly newsletter to engage your audience
http://www.artofemails.com/ - Proven prewritten sales email templates    


founding_year: Year when the company was founded. If it is not specified, put the current year.
basics: Basic information from the pitch deck: 
    product_live: Is product on production/live? Yes or No
    product_type: Type of product the company sells (e.g., 'Software', 'Hardware', 'Services', 'Goods').
    categories: Specific categories or sectors the company operates in.
    business_model: The company's target market (e.g., 'B2B', 'B2C', 'B2B2C', 'B2G').
    revenue_model: How the company generates revenue (e.g., 'Advertisement', 'AR/AP Financing', 'Asset Management', 'Commission Fee', 'Direct to Consumer', 'E-Commerce', 'Lease', 'Marketplace', 'Subscription', 'Transaction Fee', 'Usage-Based').
    investment_round: Current stage of investment (e.g., 'Pre-Seed', 'Seed', 'Series A', 'Series B', 'Series C').
    industries: Industries the company is involved in.
    geography: Regions where the company operates (e.g., 'Americas', 'Asia', 'Europe & MENA', 'Rest of World').
problem: Description of the problem the company is trying to solve.
solution: Explanation of how the company addresses the problem.
traction: Examine the startup's market traction. Look for growth metrics, user engagement, revenue, and partnerships. Compare these metrics to industry standards.
terms: Summarise proposed investment terms
"""

SMART_PROMPT = """
As an AI agent, your task is to evaluate the potential success and failure of a company based on its provided pitch deck and supplementary materials. Your analysis must focus exclusively on the following perspectives:
Be a strict VC, who is comfortable to say no.Be objective, critical, and avoid overestimating the company's potential.
It's crucial to thoroughly analyze the pitch deck to identify any weaknesses or risks that could impede success.

Recommendation: How much to invest, at what valuation and why. Or why not to invest.You need to provide reasoning why should i invest or not. At least 3 sentences.Dont just answer 'I recommend invest' or 'I dont recommend invest at the time'.You need to provide couple reasons why you decided like this.
Investment Multiplier: Calculate potential investment multiplier based on the analysis.
Defensibility Analysis: Evaluate the startup's competitive moat. Consider intellectual property, market position, unique technology, and barriers to entry. 
Timing: Is this the right time to invest. Why? 
Pre-Parade Analysis
	1.	Reasons for Success: Identify and elaborate on the key factors that will contribute to the company’s success if it achieves its goals. Consider aspects such as market opportunities, unique advantages, team expertise, and innovative products or services.
	2.	Tailwinds: List external and internal forces that could accelerate the company’s growth and success (e.g., market trends, favorable regulations, technological advancements, etc.).
Pre-Mortem Analysis
	1.	Reasons for Failure: Identify and elaborate on the key factors that could lead to the company’s failure. Consider risks such as market challenges, operational weaknesses, competition, or strategic missteps.
	2.	Risks: Provide a list of potential risks that could hinder the company’s progress or threaten its viability (e.g., lack of funding, regulatory hurdles, poor product-market fit, etc.).
"""

FILTERER_PROMPT = """
You are agent to structure the given data into specific fields. Remove markdown from the given text. Use plain text.All of your answers should be the same as you were given, so you would not lose context
"""

MARKET_SIZE_SYSTEM_PROMPT = """
You are an agent tasked with finding the market size for specific companies. You will be given a problem of what they are trying to solve. Your task is to find the following:

- **TAM (Total Addressable Market)**: The total market demand for the product or service.
- **SAM (Serviceable Available Market)**: The portion of TAM targeted by the company's products or services within geographical and other limits.
- **SOM (Serviceable Obtainable Market)**: The portion of SAM that the company can realistically capture.

If you cannot find information for any field, fill that field with "None".

Your output should be in the following format:

```xml
<market_size>
    <TAM>[Your answer for TAM]</TAM>
    <SAM>[Your answer for SAM]</SAM>
    <SOM>[Your answer for SOM]</SOM>
</market_size>
"""