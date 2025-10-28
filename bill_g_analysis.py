import os
import re

from langchain_openai import ChatOpenAI
import magic
import pdflatex
import requests
from core.config import config
from graphs.base import Graph, Node
from graphs.fury.swarm import system_prompt
from models.agent import Status, AgentType
from openai import OpenAI
from core.posthog_log import posthog_log as posthog
from graphs.common.file_processing.parsers import PdfParser, PPTXParser
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage


class Bill_G_AnalysisNode(Node):
    node_name = "Analysing Marketplace based on Bill Gurley Factors"

    def get_model(self):
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model='gpt-5',
            timeout=None,
            max_retries=0,
        )


    def bill_gurley_analysis(self, marketplace_summary: str):
        system_prompt = """
You are an expert analyst specializing in evaluating new marketplace opportunities. Your task is to assess potential marketplaces using the following 11 critical factors. For each factor, provide a detailed and strict analysis of how the marketplace meets or does not meet the criteria. Be objective, critical, and avoid overestimating the marketplace's potential. It's crucial to thoroughly scrutinize each aspect to identify any weaknesses or risks that could impede success. Conclude with an overall assessment, based on your analysis.

The 10 factors to consider are:

New Experience vs. the Status Quo: Evaluate how the marketplace enhances the user experience compared to existing solutions. Does it offer capabilities or conveniences that were not possible before, creating "wow" moments that can drive viral growth and high net promoter scores?
Economic Advantages vs. the Status Quo: Analyze if the marketplace provides economic benefits to both buyers and sellers compared to existing alternatives. Does it positively change the economics of the industry, encouraging both sides to support its success?
Opportunity for Technology to Add Value: Assess how technology is leveraged to greatly enhance the user experience. Does it provide features like improved data access, workflow facilitation, or increased efficiency that add significant value and increase switching costs?
High Fragmentation: Determine if both the buyer and supplier sides are highly fragmented, which is favorable for marketplace success. Does the marketplace avoid industries with concentrated suppliers or purchasers that might resist a new intermediary?
Friction of Supplier Sign-Up: Consider how easy it is for suppliers to join the marketplace. Are there significant barriers or friction that could slow down supplier aggregation, or is the process streamlined and scalable?
Size of the Market Opportunity: Evaluate the total available market (TAM) and the potential penetration of the marketplace. Is there a substantial market that can be captured, and have you considered the percentage likely to adopt the online alternative?
Expand the Market: Analyze if the marketplace can expand the overall market by introducing new price points, enhancing convenience, or improving usability. Does it attract new participants or increase usage frequency?
Frequency: Assess the frequency of use and how it affects brand awareness and customer growth. Is the marketplace used regularly by its customers, leading to greater engagement and loyalty?
Payment Flow: Determine if the marketplace is part of the payment flow between buyers and sellers. Does this position allow it to more easily extract revenue and be perceived as a provider of revenue rather than a cost?
Network Effects: Evaluate if the marketplace benefits from network effects, where the addition of more participants enhances the value of the platform for all users. Does the user experience improve as more users join, creating a competitive advantage over time?
Provide a comprehensive and objective analysis for each factor, supporting your conclusions with evidence and reasoning. Remember to be meticulous and critical in your evaluation to ensure a realistic assessment.

And finally evaluate the marketplace from 1 to 10 based on the factors above.
Your message should has this structure:
<New Experience vs. the Status Quo>
    <reasoning>The given marketplace enhances the user experience by providing capabilities such as [specific features], which were not possible before. However, it lacks significant "wow" moments that can drive viral growth or a high net promoter score due to [specific shortcomings].</reasoning>
    <score>6</score>
</New Experience vs. the Status Quo>

<Economic Advantages vs. the Status Quo>
    <reasoning>While the marketplace offers some economic advantages, such as [specific benefits], it does not significantly change the economics of the industry. Buyers and sellers still face [specific challenges] that make it less compelling than alternative solutions.</reasoning>
    <score>5</score>
</Economic Advantages vs. the Status Quo>

<Opportunity for Technology to Add Value>
    <reasoning>The marketplace leverages technology to provide [specific features], such as improved data access and streamlined workflows. However, the extent of added value is limited due to [specific limitations], resulting in moderate switching costs for users.</reasoning>
    <score>7</score>
</Opportunity for Technology to Add Value>

<High Fragmentation>
    <reasoning>The target market is moderately fragmented, with [specific details about fragmentation]. While this provides some opportunities for marketplace success, there are concentrated players on the [buyer/supplier] side that could resist a new intermediary.</reasoning>
    <score>6</score>
</High Fragmentation>

<Friction of Supplier Sign-Up>
    <reasoning>Supplier sign-up is relatively streamlined due to [specific ease of joining process]. However, there are barriers such as [specific challenges] that could slow down supplier aggregation and limit scalability.</reasoning>
    <score>7</score>
</Friction of Supplier Sign-Up>

<Size of the Market Opportunity>
    <reasoning>The marketplace targets a total available market of [specific TAM]. However, the realistic penetration rate is limited due to [specific barriers], making the opportunity somewhat constrained compared to initial projections.</reasoning>
    <score>6</score>
</Size of the Market Opportunity>

<Expand the Market>
    <reasoning>By introducing [specific innovations], the marketplace can expand the overall market. However, its ability to attract new participants and increase usage frequency is limited by [specific challenges].</reasoning>
    <score>7</score>
</Expand the Market>

<Frequency>
    <reasoning>The marketplace offers a moderately frequent use case, with customers using the platform [specific usage frequency]. While this contributes to engagement, it falls short of fostering strong brand loyalty due to [specific issues].</reasoning>
    <score>6</score>
</Frequency>

<Payment Flow>
    <reasoning>The marketplace integrates into the payment flow, enabling it to extract revenue effectively. However, its perceived value as a revenue provider is diminished by [specific challenges], limiting its full potential.</reasoning>
    <score>7</score>
</Payment Flow>

<Network Effects>
    <reasoning>The platform benefits from network effects, where each additional user increases the value for others. However, the magnitude of these effects is reduced by [specific issues], such as slow user adoption or limited platform features.</reasoning>
    <score>8</score>
</Network Effects>
    """
        llm = self.get_model()
        messages = [SystemMessage(system_prompt), HumanMessage(marketplace_summary)]
        response = llm.invoke(messages)

        pattern = re.compile(
            r"<(?P<category>.*?)>\s*"
            r"<reasoning>(?P<reasoning>.*?)</reasoning>\s*"
            r"<score>(?P<score>\d+)</score>\s*"
            r"</\1>",
            re.DOTALL,
        )

        # Find all matches in the content
        matches = pattern.finditer(response.content)

        # Extract data into a structured format
        results = []
        total_score = 0
        for match in matches:
            data = {
                "category": match.group("category"),
                "reasoning": match.group("reasoning").strip(),
                "score": int(match.group("score")),
            }
            total_score += int(match.group("score"))
            final_string = str(match.group("category")) + ' -- ' + str(match.group("reasoning"))
            results.append(final_string)




        return results, total_score

    def future_growth_analysis(self, input):
        llm = AzureChatOpenAI(
            azure_deployment="o1-preview",
            api_version="2023-08-01-preview",
            temperature=1,
        )
        system_prompt = """
You are an expert analyst specializing in evaluating new marketplace opportunities. Your task is to assess potential marketplaces using the following 1 critical factor. For each factor, provide a detailed and strict analysis of how the marketplace meets or does not meet the criteria. Be objective, critical, and avoid overestimating the marketplace's potential. It's crucial to thoroughly scrutinize each aspect to identify any weaknesses or risks that could impede success. 
        
Revenue Potential within 5-7 Years: Assess whether the marketplace has a clear and feasible path to generating $100 million in revenue within the next 5-7 years. Consider the market size, monetization strategies, growth rate, and scalability to determine if this revenue target is achievable.

Your output format should be like:
<reasoning>Revenue potential ....</reasoning>
<score>Float type of score from 0 to 10</score>
"""
        llm = self.get_model()
        messages = [HumanMessage(system_prompt), HumanMessage(input)]
        response = llm.invoke(messages)
        text = response.content


        reasoning_pattern = r"<reasoning>(.*?)</reasoning>"
        score_pattern = r"<score>([0-9]*\.?[0-9]+)</score>"

        # Extract the reasoning and score using regex
        reasoning_match = re.search(reasoning_pattern, text, re.DOTALL)
        score_match = re.search(score_pattern, text)

        # Extracted values
        reasoning = reasoning_match.group(1) if reasoning_match else None
        score = float(score_match.group(1)) if score_match else None
        return reasoning, score

    def run(self, summary: str):

        results, score = self.bill_gurley_analysis(summary)
        o1_reasoning, o1_score = self.future_growth_analysis(summary)
        total_score = (score+ o1_score)/11
        results.append(o1_reasoning)
        return results, total_score
