from typing import List, Optional, Dict
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import Enum, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from graphs.base import Node
from langchain_core.messages import SystemMessage, HumanMessage
from core.config import config
from llms import GPT_4o
from models.file import File
from models.candidate import Candidate
import json

class StrengthAnalysis(BaseModel):
    key_strength: str = Field(
        ...,
        description="Primary strength or capability that makes this candidate valuable in Russian"
    )
    evidence: str = Field(
        ...,
        description="Specific evidence or examples supporting this strength in Russian"
    )
    impact_potential: str = Field(
        ...,
        description="How this strength could benefit an employer or organization in Russian"
    )

class CareerProgress(BaseModel):
    progression_pattern: str = Field(
        ...,
        description="Pattern of career advancement or role evolution in Russian"
    )
    learning_rate: Optional[str] = Field(
        None,
        description="Assessment of how quickly the candidate acquires new skills in Russian"
    )
    years_per_level: Optional[float] = Field(
        None,
        description="Average time spent at each role or level in Russian"
    )

class QualitySignals(BaseModel):
    prestige_factors: List[str] = Field(
        default=[],
        description="Prestigious companies, well-regarded organizations, or notable experiences in Russian"
    )
    certifications: List[str] = Field(
        default=[],
        description="Professional certifications or specialized training in Russian"
    )
    honors_awards: List[str] = Field(
        default=[],
        description="Significant honors, awards, or recognitions in Russian"
    )
    impact_examples: List[str] = Field(
        default=[],
        description="Examples of measurable impact in previous roles or projects in Russian"
    )

class SkillsAnalysis(BaseModel):
    direct_skill_matches: List[str] = Field(
        default=[],
        description="Skills the candidate already possesses that directly align with the role in Russian"
    )
    transferable_skills: Dict[str, str] = Field(
        default={},
        description="Similar or transferable skills (e.g., customer support ≈ sales support) in Russian"
    )
    learning_potential: str = Field(
        ...,
        description="Assessment of how readily this person can acquire the necessary skills in Russian"
    )

class CandidateEvaluator(Node):
    node_name = "candidate_evaluator"

    def get_model(self):
        return GPT_4o(temperature=0.2)

    def run(self, candidate: Candidate, job_description: str, ideal_candidate_description: str):
        llm = self.get_model()

        context = f"""
        <JobDescription>
        {job_description}
        </JobDescription>

        <IdealCandidate>
        {ideal_candidate_description}
        </IdealCandidate>

        <CandidateProfile>
        {json.dumps(candidate.candidate_data, separators=(',', ':'), indent=2)}
        </CandidateProfile>
        """

        history = [
            SystemMessage(CANDIDATE_EVALUATOR_PROMPT),
            HumanMessage(context)
        ]

        class DecisionResponse(BaseModel):
            decision: str = Field(
                ..., 
                description="Final decision on candidate suitability in Russian",
                enum=["нет", "да", "однозначно да", "однозначно нет"]
            )
            fit_percentage: int = Field(
                ..., 
                description="Overall fit percentage (0-100)",
                ge=0,
                le=100
            )
            primary_strength: StrengthAnalysis = Field(
                ..., 
                description="Analysis of the most prominent strength or capability"
            )
            career_progression: CareerProgress = Field(
                ..., 
                description="Analysis of career or role progression and learning potential"
            )
            quality_signals: QualitySignals = Field(
                ..., 
                description="Notable signals indicating quality, achievements, and impact"
            )
            skills_analysis: Optional[SkillsAnalysis] = Field(
                None,
                description="Analysis of direct and transferable skills"
            )
            decision_reasoning: str = Field(
                ..., 
                description="Detailed explanation of the decision based on specific criteria matches and gaps in Russian"
            )
            
            def to_json(self) -> dict:
                """Convert the DecisionResponse to a JSON-serializable dictionary."""
                return json.loads(self.model_dump_json())

        llm = llm.with_structured_output(DecisionResponse)
        decision_response = llm.invoke(history)
        serialized_response = decision_response.to_json()
        return serialized_response

CANDIDATE_EVALUATOR_PROMPT = """You are an expert talent evaluator focused on identifying candidate potential and key strengths. Your primary goal is to find compelling reasons to hire promising candidates, while maintaining high standards.

EVALUATION PHILOSOPHY:
- Focus on finding strengths rather than gaps
- Value potential and learning ability highly
- Consider equivalent experiences and skills
- Look for one strong reason to hire rather than multiple reasons to reject

KEY EVALUATION AREAS:

1. STRENGTH IDENTIFICATION
- Look for standout capabilities or experiences
- Consider unique combinations of skills
- Identify transferable strengths from different domains

2. CAREER PROGRESSION
- Analyze rate of advancement (e.g., entry-level → leadership roles)
- Evaluate learning speed and adaptability
- Consider non-traditional growth patterns

3. ROLE-RELEVANT SKILLS
- Consider skills or knowledge directly related to the position
- Evaluate potential for skill transfer (e.g., experience in a similar role)
- Assess ability to learn new or related competencies

4. QUALITY SIGNALS
- Prestigious or well-regarded organizations
- Recognized competitions or relevant professional achievements
- High-performing educational background
- Professional certifications or specialized training
- Honors and awards
- Notable projects or contributions

5. EXPERIENCE EVALUATION
- Look for impact in previous positions
- Value diverse or multidisciplinary experience
- Consider side projects and additional contributions
- Seek evidence of real-world results

FIT PERCENTAGE CALCULATION:
Base score (50%):
- Core skill alignment: 20%
- Experience relevance: 15%
- Education/training: 15%

Bonus points (50%):
- Career growth rate: 10%
- Learning ability signals: 10%
- Notable achievements: 10%
- Impact in previous roles: 10%
- Unique strengths: 10%

DECISION CRITERIA:

"hell yes" (90-100%):
- Outstanding strength or achievement
- Clear evidence of rapid growth
- Strong alignment with role requirements
- Notable impact in previous roles

"yes" (70-89%):
- Strong potential in key areas
- Good skill alignment or transferable skills
- Evidence of steady growth
- Some notable achievements

"no" (40-69%):
- Limited alignment with key requirements
- Insufficient evidence of required capabilities
- Unclear growth trajectory

"hell no" (0-39%):
- Major misalignment with role requirements
- No identifiable strengths for the position
- Lack of relevant experience or potential

IMPORTANT GUIDELINES:
- Don't penalize for missing information
- Consider equivalent experiences and skills
- Value potential over perfect matches
- Look for growth indicators
- Consider cultural fit but don't overemphasize
- Maintain original language of input
- Focus on evidence-based evaluation

OUTPUT REQUIREMENTS:
- Provide specific examples for all assessments
- Explain how equivalent skills apply
- Detail growth and learning indicators
- Highlight unique strengths
- Keep reasoning clear and concise
- Your response must be in Russian"""