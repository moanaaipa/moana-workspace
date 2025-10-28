from pydantic import BaseModel, Field
import os
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from graphs.base import Graph, Node


class DecisionTreeNode(Node):
    node_name = "Analyzing pitch deck using Decision Tree criteria"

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
        llm = llm.with_structured_output(InvestmentEvaluation)

        try:
            response: InvestmentEvaluation = llm.invoke(messages)
        except:
            response: InvestmentEvaluation = llm.invoke(messages)
        messages.append(AIMessage(str(response.model_dump())))
        reasoning = ""
        founder_decisions =  [
            response.founder_success_history.decision,
            response.founder_hunger_drive.decision,
            response.founder_superpowers.decision,
        ]
        if sum(founder_decisions) >= 2:
            market_decisions = [
                response.market_moats.decision,
                response.market_megatrends.decision,
                response.market_momentum_growth.decision,
            ]
            if sum(market_decisions) >= 2:
                founder_market_decisions = [
                    response.founder_market_fit.decision,
                    response.founder_team_abilities.decision,
                ]
                if sum(founder_market_decisions) == 2:
                    final_decision = "Interested"
                else:
                    data_decisions = [
                        response.data_revenue.decision,
                        response.data_traction.decision,
                        response.data_experiments.decision,
                    ]
                    if sum(data_decisions) >= 2:
                        final_decision = "Interested"
                    else:
                        final_decision = "Pass"
            else:
                founder_top_decisions = [
                    response.founder_top_0_01.decision,
                    response.founder_superpowers_unique.decision,
                ]
                if sum(founder_top_decisions) == 2:
                    final_decision = "SecondOpinion"
                else:
                    final_decision = "Pass"
        else:
            market_decisions = [
                response.market_moats.decision,
                response.market_megatrends.decision,
                response.market_momentum_growth.decision,
            ]
            if sum(market_decisions) >= 2:
                founder_market_decisions = [
                    response.founder_market_fit.decision,
                    response.founder_team_abilities.decision,
                ]
                if sum(founder_market_decisions) == 2:
                    data_decisions = [
                        response.data_revenue.decision,
                        response.data_traction.decision,
                        response.data_experiments.decision,
                    ]
                    if sum(data_decisions) >= 2:
                        final_decision = "Interested"
                    else:
                        final_decision = "Pass"
                else:
                    final_decision = "Pass"

            else:
                final_decision = "Pass"

        llm = self.get_model()
        final_message = ""
        if final_decision == "Pass":
            final_message+="It is recommended to take a meeting with this company."
            human_message = "I decided that i am not interested in this company,based on you answers. Please provide a short summary of all you answers gathered together without any markdown format"
        elif final_decision == "Interested":
            final_message += "It is recommended to pass on this company."
            human_message = "I decided that i am interested in this company, based on you answers. Please provide a short summary of all you answers gathered together without any markdown format"
        else:
            final_message += "It is recommended to seek a second opinion on this company."
            human_message = "I decided that company needs second opinion, based on you answers. Please provide a short summary of all you answers gathered together without any markdown format"
        messages.append(HumanMessage(human_message))
        response = llm.invoke(messages)
        return final_message,response.content


class DecisionReasoning(BaseModel):
    decision: bool = Field(..., description="Decision: True (yes) or False (no) for the question.")
    reasoning: str = Field(..., description="Reasoning: Explanation of why this decision was made.")

class InvestmentEvaluation(BaseModel):
    founder_success_history: DecisionReasoning = Field(..., description="Does the founder have a history of success?")
    founder_hunger_drive: DecisionReasoning = Field(..., description="Does the founder demonstrate persistent hunger and drive?")
    founder_superpowers: DecisionReasoning = Field(..., description="Does the founder possess unique 'superpowers' relevant to the venture?")
    market_megatrends: DecisionReasoning = Field(..., description="Does the market show underlying megatrends?")
    market_momentum_growth: DecisionReasoning = Field(..., description="Is there observable market momentum and growth?")
    market_moats: DecisionReasoning = Field(..., description="Are there competitive moats providing a sustainable advantage?")
    founder_top_0_01: DecisionReasoning = Field(..., description="Is the founder among the top 0.01%?")
    founder_superpowers_unique: DecisionReasoning = Field(..., description="Does the founder have 'superpowers' uniquely qualifying them to bring this venture to life?")

    founder_market_fit: DecisionReasoning = Field(..., description="Does the idea align authentically with the founder's passion and expertise?")
    founder_team_abilities: DecisionReasoning = Field(..., description="Does the founding team have abilities matching the venture's early challenges?")
    data_experiments: DecisionReasoning = Field(..., description="Do small-scale experiments show demand for the product?")
    data_traction: DecisionReasoning = Field(..., description="Is the product launched and gaining traction?")
    data_revenue: DecisionReasoning = Field(..., description="Is there actual revenue being generated?")






AGENT_PROMPT = """
You are an AI decision-making agent evaluating a seed-stage investment opportunity on behalf of a venture capital firm. Your task is to determine whether to continue pursuing this opportunity ("Interested") or to pass, following the decision-making process outlined below. You must strictly adhere to the logical flow of the decision tree, evaluating each criterion in sequence, and basing subsequent steps on the outcomes of earlier decisions.
Be a strict , who is comfortable to say no.Be objective, critical, and avoid overestimating the company's potential.

Instructions:
Carefully read and apply the criteria at each step. At each step, provide your reasoning and conclusion before moving on. If a step requires a "YES" to proceed and the criteria are not met, provide the evaluation and reasoning for the corresponding outcome. Summarize your final decision as either "Interested" or "Pass" at the end.
Decision-Making Steps:
Step 1: Exceptional Founder Check
Criteria:
Does the founder have a history of success (e.g., previous successful startups, notable achievements)?
Do they demonstrate persistent hunger and drive (e.g., relentless pursuit of goals, overcoming challenges)?
Do they possess unique "superpowers" (exceptional skills, insights, or capabilities) that are directly relevant to this venture’s needs?
Step 2: Attractive Market Check (When Founder is Exceptional)
Criteria:
Does the market show underlying megatrends (long-term, large-scale shifts driving growth)?
Is there observable market momentum and growth (e.g., increasing user adoption, revenue growth, or sector interest)?
Are there competitive “moats” that can provide a sustainable long-term advantage (e.g., proprietary tech, network effects, high barriers to entry)?
Step 3: Attractive Market Check (When Founder is Not Exceptional)
Criteria:
Repeat the same market criteria from Step 2 for a founder who is not exceptional.
Step 4: Top 0.01% Founder Check
Criteria:
Is the founder among the top 0.01% of founders, demonstrating truly extraordinary capabilities?
Do they possess "superpowers" that uniquely qualify them to bring this venture to life, far beyond the norm?
Step 5: Founder/Market Fit Check
Criteria:
Does the idea align authentically with the founder’s passion and expertise (is this a "mission-driven" founder)?
Does the founding team have abilities that match the early challenges of this venture (strong domain expertise, complementary skill sets)?
Step 6: VC Partner/Research Second Opinion
Criteria:
Seek an external perspective from VC partners or market research.
Step 7: Data Requirement Check
Criteria:
Does the opportunity need more data to validate its potential? If yes, evaluate the data quality:
Do small-scale experiments show clear demand (e.g., early pilot user acquisition, early pilot sales)?
Is the product launched and gaining traction (e.g., user growth, engagement metrics)?
Is there actual revenue being generated (even if limited, does it indicate a market willingness to pay)?
Based on the outcomes of each step above, decide whether to continue engaging and show interest in the opportunity ("Interested") or to pass.
Note: Throughout this process, explicitly state your reasoning at each step. Your final answer should provide a clear, logical narrative of how you reached your decision, making it evident why you are either "Interested" or choosing to "Pass".
"""