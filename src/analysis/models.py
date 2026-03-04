from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field
from typing import List, Optional


class TrafficLightColor(str, Enum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"


class VerdictType(str, Enum):
    PASS = "Pass"
    MAYBE = "Maybe"
    INVEST = "Invest"


class TrafficLightIndicator(BaseModel):
    name: str = Field(..., description="Name of the criterion")
    score: int = Field(..., ge=1, le=10, description="Score from 1 to 10")
    color: TrafficLightColor = Field(..., description="Traffic light color based on score")
    short_feedback: str = Field(..., description="Brief feedback for this criterion")


class OnePagerData(BaseModel):
    company_name: str = Field(..., description="Name of the company")
    tagline: str = Field(..., description="One-liner tagline")
    logo_image_base64: Optional[str] = Field(None, description="Base64-encoded logo image")
    basics_summary: str = Field(..., description="2-sentence summary of basics")
    problem_summary: str = Field(..., description="2-sentence problem summary")
    solution_summary: str = Field(..., description="2-sentence solution summary")
    traction_summary: str = Field(..., description="2-sentence traction summary")
    team_summary: str = Field(..., description="2-sentence team summary")
    market_summary: str = Field(..., description="2-sentence market summary")
    competition_summary: str = Field(..., description="2-sentence competition summary")
    indicators: List[TrafficLightIndicator] = Field(..., description="10 traffic light indicators")
    verdict: VerdictType = Field(..., description="Investment verdict")
    verdict_reasoning: str = Field(..., description="Brief reasoning for verdict")
    pros: List[str] = Field(..., description="List of pros (max 5)")
    cons: List[str] = Field(..., description="List of cons (max 5)")
    red_flags: List[str] = Field(..., description="List of red flags from low-scoring criteria")


class Basics(BaseModel):
    product_live: str = Field(..., description="Is product on production/live? Yes or No")
    product_type: str = Field(..., description="Type of product the company sells (e.g., 'Software', 'Hardware', 'Services', 'Goods').")
    categories: List[str] = Field(..., description="Specific categories or sectors the company operates in.")
    business_model: str = Field(..., description="The company's target market (e.g., 'B2B', 'B2C', 'B2B2C', 'B2G').")
    revenue_model: List[str] = Field(
        ...,
        description=(
            "How the company generates revenue (e.g., 'Advertisement', 'AR/AP Financing', 'Asset Management', "
            "'Commission Fee', 'Direct to Consumer', 'E-Commerce', 'Lease', 'Marketplace', 'Subscription', "
            "'Transaction Fee', 'Usage-Based'). Can have multiple revenue models."
        )
    )
    investment_round: str = Field(..., description="Current stage of investment (e.g., 'Pre-Seed', 'Seed', 'Series A', 'Series B', 'Series C').")
    industries: List[str] = Field(..., description="Industries the company is involved in.")
    geography: List[str] = Field(..., description="Regions where the company operates (e.g., 'Americas', 'Asia', 'Europe & MENA', 'Rest of World').")


class Founder(BaseModel):
    name: str = Field(..., description="Founder's name")
    profile_url: Optional[str] = Field(..., description="URL to founder's profile")
    profile_info: Optional[str] = Field(..., description="Quick info about the founder")


class Source(BaseModel):
    name: str = Field(..., description="Source name")
    url: str = Field(..., description="Source URL")


class MarketSize(BaseModel):
    TAM: str = Field(..., description="Total Addressable Market.")
    SAM: str = Field(..., description="Serviceable Available Market.")
    SOM: str = Field(..., description="Serviceable Obtainable Market.")
    sources: List[Source] = Field(..., description="Sources of information")


class RecentNews(BaseModel):
    news: List[str] = Field(..., description="News")
    urls: List[str] = Field(..., description="Source")


class SimilarCompany(BaseModel):
    name: str = Field(..., description="Name of the company")
    website: str = Field(..., description="Website of the company")
    info: str = Field(..., description="Information about company's revenue and investment rounds")
    recent_news: RecentNews = Field(..., description="Recent news about the company")


class CompanyAnalysis(BaseModel):
    company_name: str = Field(..., description="Name of the company")
    tagline: str = Field(..., description="One liner tagline of the company. Short, precise and to the point")

    recommendation: str = Field(
        ...,
        description=(
            "How much to invest, at what valuation and why. Or why not to invest."
        )
    )
    decision_tree: str = Field(..., description="Desicion based on desicion tree")
    tree_reasoning: str = Field(..., description="Tree reasoning")

    bill_gurley_analysis: List[str] = Field(..., description="10 factors based on Bill Gurley's analysis")
    bill_gurley_score: float = Field(..., description="10 factors based on Bill Gurley's analysis score")

    pre_parade: str = Field(
        ..., 
        description=(
            "Pre-Parade Analysis. "
	        "1.	Reasons for Success: Identify and elaborate on the key factors that will contribute to the company’s success if it achieves its goals. Consider aspects such as market opportunities, unique advantages, team expertise, and innovative products or services. "
	        "2.	Tailwinds: List external and internal forces that could accelerate the company’s growth and success (e.g., market trends, favorable regulations, technological advancements, etc.)."
        )
    )

    pre_mortem: str = Field(
        ..., 
        description=(
            "Pre-Mortem Analysis. "
	        "1.	Reasons for Failure: Identify and elaborate on the key factors that could lead to the company’s failure. Consider risks such as market challenges, operational weaknesses, competition, or strategic missteps. "
	        "2.	Risks: Provide a list of potential risks that could hinder the company’s progress or threaten its viability (e.g., lack of funding, regulatory hurdles, poor product-market fit, etc.)."
        )
    )

    basics: Basics = Field(..., description="Basic information from the pitch deck")

    team: List[Founder] = Field(..., description="Information about the founders")

    problem: str = Field(..., description="Description of the problem the company is trying to solve.")

    solution: str = Field(..., description="Explanation of how the company addresses the problem.")

    traction: str = Field(
        ...,
        description=(
            "Examine the startup's market traction. Look for growth metrics, user engagement, revenue, and partnerships. "
            "Compare these metrics to industry standards."
        )
    )

    investment_multiplier: str = Field(..., description="Calculate potential investment multiplier based on the analysis")

    market: MarketSize = Field(..., description="Market size information")

    similar_companies: List[SimilarCompany] = Field(..., description="Similar companies")

    recent_news: RecentNews = Field(..., description="Recent news about the company")

    pitch_deck_quality: 'PitchDeckEvaluation' = Field(..., description="Pitch deck quality analysis based on YC pitch deck criteria")
    pitch_deck_qa: 'PitchDeckAnswers' = Field(..., description="Pitch deck q&a")

    defensibility_analysis: str = Field(
        ...,
        description=(
            "Evaluate the startup's competitive moat. Consider intellectual property, market position, unique "
            "technology, and barriers to entry."
        )
    )

    timing: str = Field(
        ...,
        description=(
            "Discuss the market timing for the startup's product or service. Consider market trends, consumer readiness, "
            "and competitive landscape."
        )
    )

    terms: str = Field(
        ...,
        description=(
            "Summarise proposed investment terms"
        )
    )


def rebuild_models():
    """
    Rebuild CompanyAnalysis model after forward references are resolved.
    Call this after importing PitchDeckEvaluation and PitchDeckAnswers.
    """
    try:
        from .yc_analysis import PitchDeckEvaluation
        from .yc_applicant_qa import PitchDeckAnswers
        CompanyAnalysis.model_rebuild()
    except Exception as e:
        print(f"Warning: Could not rebuild CompanyAnalysis model: {e}")
