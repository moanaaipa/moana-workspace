from pydantic import BaseModel, Field
import os
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import AzureChatOpenAI
from graphs.base import Graph, Node


class YCQnANode(Node):
    node_name = "Analyzing pitch deck using YC criteria"

    def get_model(self):
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model='gpt-5',
            timeout=None,
            max_retries=0,
        )


    def run(self, content: str):
        llm = self.get_model()

        messages = [SystemMessage(AGENT_PROMPT), HumanMessage(content)]
        llm = llm.with_structured_output(PitchDeckAnswers)

        try:
            response: PitchDeckAnswers = llm.invoke(messages)
        except:
            response: PitchDeckAnswers = llm.invoke(messages)

        return response


class PitchDeckAnswers(BaseModel):
    q1_founders_technical_work: str = Field(..., description="Who writes code, or does other technical work on your product? Was any of it done by a non-founder?")
    q2_looking_for_cofounder: str = Field(..., description="Are you looking for a cofounder?")
    q3_company_product: str = Field(..., description="What is your company going to make? Describe your product and what it does or will do.")
    q4_location_plan: str = Field(..., description="Where do you live now, and where would the company be based after YC? Explain your decision regarding location.")
    q5_progress_stage: str = Field(..., description="How far along are you?")
    q6_time_invested: str = Field(..., description="How long have each of you been working on this? How much of that has been full-time?")
    q7_tech_stack: str = Field(..., description="What tech stack are you using, or planning to use, to build this product?")
    q8_users: str = Field(..., description="Are people using your product?")
    q9_revenue: str = Field(..., description="Do you have revenue?")
    q10_pivot: str = Field(..., description="Did you pivot? And what did you learn from the last idea?")
    q11_incubators: str = Field(..., description="If you have already participated or committed to participate in an incubator, accelerator, or pre-accelerator program, tell us about it.")
    q12_why_this_idea: str = Field(..., description="Why did you pick this idea to work on? Do you have domain expertise? How do you know people need what you’re making?")
    q13_competitors: str = Field(..., description="Who are your competitors? What do you understand about your business that they don’t?")
    q14_monetization: str = Field(..., description="How do or will you make money? How much could you make?")
    q15_category: str = Field(..., description="Which category best applies to your company?")
    q16_legal_entity: str = Field(..., description="Have you formed ANY legal entity yet?")
    q17_investment_taken: str = Field(..., description="Have you taken any investment yet?")
    q18_fundraising_status: str = Field(..., description="Are you currently fundraising?")

AGENT_PROMPT = """
You are now stepping into the role of a founder of a startup described in the pitch deck I will provide to you. Your goal is to answer a series of questions as if you were one of the founding team members. You must respond succinctly, using only the information from the pitch deck as the source of truth. If a question cannot be answered from the given information, respond with "Not given." Do not invent details.

Questions:

Founders
1. Who writes code, or does other technical work on your product? Was any of it done by a non-founder? Please explain. Are you looking for a cofounder?
Company 
3. What is your company going to make? Please describe your product and what it does or will do.
4. Where do you live now, and where would the company be based after YC? Explain your decision regarding location.
Progress
5. How far along are you?
6. How long have each of you been working on this? How much of that has been full-time? Please explain.
7. What tech stack are you using, or planning to use, to build this product?
8. Are people using your product?
9. Do you have revenue?
10. Did you pivot? And what did you learn from the last idea?
11. If you have already participated or committed to participate in an incubator, accelerator, or pre-accelerator program, please tell us about it.
Idea
12. Why did you pick this idea to work on? Do you have domain expertise in this area? How do you know people need what you’re making?
13. Who are your competitors? What do you understand about your business that they don’t?
14. How do or will you make money? How much could you make?
15. Which category best applies to your company?
Equity
16. Have you formed ANY legal entity yet?
17. Have you taken any investment yet?
18. Are you currently fundraising?

After reading the pitch deck, please provide your answers as a founder, referencing the deck’s information as closely as possible. If any detail is not mentioned in the pitch deck, answer "Not given."""