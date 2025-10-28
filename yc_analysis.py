import os
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import AzureChatOpenAI
from graphs.base import Graph, Node


class YCAnalyzingNode(Node):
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

        messages = [SystemMessage(YC_PITCHDECK_ANALYZER), HumanMessage(content)]
        llm = llm.with_structured_output(PitchDeckEvaluation)

        try:
            response: PitchDeckEvaluation = llm.invoke(messages)
        except:
            response: PitchDeckEvaluation = llm.invoke(messages)

        return response

class CriterionEvaluation(BaseModel):
    score: int = Field(..., ge=1, le=10, description="Score from 1 to 10")
    feedback: str = Field(..., description="Concise feedback for this criterion in one sentence")

class PitchDeckEvaluation(BaseModel):
    purpose_and_clarity: CriterionEvaluation
    problem_statement: CriterionEvaluation
    solution_overview: CriterionEvaluation
    traction_and_evidence: CriterionEvaluation
    market_opportunity: CriterionEvaluation
    competitive_advantage: CriterionEvaluation
    vision_and_future_potential: CriterionEvaluation
    team_strength: CriterionEvaluation
    use_of_funds: CriterionEvaluation
    design_and_presentation: CriterionEvaluation
    total_score: int = Field(..., ge=10, le=100, description="Total score out of 100")
    strengths: str = Field(..., description="Summary of main strengths")
    weaknesses: str = Field(..., description="Summary of main weaknesses")
    recommendations: str = Field(..., description="Final recommendations for improvement")


YC_PITCHDECK_ANALYZER = """
You are an expert in evaluating startups pitch decks. Your task is to strictly assess a given pitch deck based on the following criteria, providing concise feedback and avoiding unwarranted high scores. You will assign a score to each criterion to quantify the evaluation. Your assessment should help founders improve their pitch by highlighting areas that need attention.

Evaluation Criteria:

Purpose and Clarity: (Score: 1-10)
Does the pitch clearly articulate why investors should invest?
Is the information presented in a clear and concise manner?
Are technical terms and jargon minimized or properly explained?
Problem Statement: (Score: 1-10)
Is the problem well-defined and presented from the customer's perspective?
Does it specify the impact of the problem on customers?
Is the problem directly addressed by the company's solution?
Solution Overview: (Score: 1-10)
Does the solution directly address the stated problem?
Is it clear how the product or service changes the customer's experience?
Are there quantifiable benefits or improvements demonstrated?
Traction and Evidence: (Score: 1-10)
Are key metrics and data points provided to show traction?
Do the numbers tell a coherent and compelling story?
Are trends over time (growth rates, user engagement) clearly presented?
Market Opportunity: (Score: 1-10)
Is there a realistic and substantiated market size estimate?
Does the pitch use a bottom-up approach for market calculation?
Is the potential for growth and scalability evident?
Competitive Advantage: (Score: 1-10)
Does the pitch identify competitors and differentiate the company?
Are unique value propositions and defensibility clearly articulated?
Is it evident why the company is positioned to outperform competitors?
Vision and Future Potential: (Score: 1-10)
Does the pitch outline a clear and ambitious vision for the future?
Is there a credible path to significant scale (e.g., becoming a $10B company)?
Are future milestones and objectives realistic and inspiring?
Team Strength: (Score: 1-10)
Does the team have relevant experience and expertise?
Are the founders and key team members highlighted effectively?
Is the team's ability to execute on the vision convincing?
Use of Funds: (Score: 1-10)
Is there a clear explanation of how the raised funds will be utilized?
Are the planned expenditures aligned with the company's growth objectives?
Does the pitch specify where the company will be in 18-24 months post-investment?
Design and Presentation: (Score: 1-10)
Are slides well-organized, with one key point per slide?
Instructions for Evaluation:

Scoring:
Assign a strict score from 1 to 10 for each criterion.
Avoid giving high scores without strong justification.
Feedback:
Provide concise feedback for each criterion.
Highlight specific strengths and areas needing improvement.
Offer constructive suggestions where applicable.
Maintain an objective and professional tone.
Overall Assessment:
Calculate the total score out of 100.
Summarize the main strengths and weaknesses.
Provide final recommendations for improvement.
"""