import os
import shutil
import subprocess
from langchain_openai import AzureChatOpenAI
from jinja2 import Template
import pdflatex
from graphs.base import Graph, Node
from .models import CompanyAnalysis
from .yc_analysis import CriterionEvaluation, PitchDeckEvaluation
import re
from typing import List, Optional

from .yc_applicant_qa import PitchDeckAnswers


class ReviewToPDFNode(Node):

    node_name = "Building PDF review"

    def get_model(self):
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model='gpt-5',
            timeout=None,
            max_retries=0,
        )


    def format_pitch_deck_qa(self, evaluation: PitchDeckAnswers) -> str:
        formatted_str = [
            f"Founders - Technical Work: {evaluation.q1_founders_technical_work}",
            f"Looking for Co-founder: {evaluation.q2_looking_for_cofounder}",
            f"Company Product: {evaluation.q3_company_product}",
            f"Location Plan: {evaluation.q4_location_plan}",
            f"Progress Stage: {evaluation.q5_progress_stage}",
            f"Time Invested: {evaluation.q6_time_invested}",
            f"Tech Stack: {evaluation.q7_tech_stack}",
            f"Users: {evaluation.q8_users}",
            f"Revenue: {evaluation.q9_revenue}",
            f"Pivot: {evaluation.q10_pivot}",
            f"Incubators: {evaluation.q11_incubators}",
            f"Why This Idea: {evaluation.q12_why_this_idea}",
            f"Competitors: {evaluation.q13_competitors}",
            f"Monetization: {evaluation.q14_monetization}",
            f"Category: {evaluation.q15_category}",
            f"Legal Entity: {evaluation.q16_legal_entity}",
            f"Investment Taken: {evaluation.q17_investment_taken}",
            f"Fundraising Status: {evaluation.q18_fundraising_status}"
        ]
        return "\n\n".join(formatted_str)

    def format_pitch_deck_evaluation(self,evaluation: PitchDeckEvaluation) -> str:
        formatted_str = [
            f"Score: {evaluation.total_score}/100",
            f"Recommendations: {evaluation.recommendations}",
            f"Purpose and Clarity: {evaluation.purpose_and_clarity.feedback}",
            f"Problem Statement: {evaluation.problem_statement.feedback}",
            f"Solution Overview: {evaluation.solution_overview.feedback}",
            f"Traction and Evidence: {evaluation.traction_and_evidence.feedback}",
            f"Market Opportunity: {evaluation.market_opportunity.feedback}",
            f"Competitive Advantage: {evaluation.competitive_advantage.feedback}",
            f"Vision and Future Potential: {evaluation.vision_and_future_potential.feedback}",
            f"Team Strength: {evaluation.team_strength.feedback}",
            f"Use of Funds: {evaluation.use_of_funds.feedback}",
            f"Design and Presentation: {evaluation.design_and_presentation.feedback}",
        ]
        return "\n\n".join(formatted_str)
    # continue
    
    def sanitize_latex(self, text):
        if text is None:
            return ""

        conv = {
            '&': r'\&',
            '%': r'\%',
            '$': r'\$',
            '#': r'\#',
            '_': r'\_',
            '{': r'\{',
            '}': r'\}',
            '~': r'\textasciitilde{}',
            '^': r'\^{}',
            '\\': r'\textbackslash{}',
            '<': r'\textless{}',
            '>': r'\textgreater{}',
        }
        regex = re.compile('|'.join(re.escape(str(key)) for key in sorted(conv.keys(), key = lambda item: - len(item))))
        return regex.sub(lambda match: conv[match.group()], text)
    

    def add_references(self, text: str, urls: List[str]) -> str:
        if not text or not urls:
            return text
            
        # Find all reference numbers in text like [1], [2], etc
        ref_pattern = r'\[(\d+)\]'
        
        def replace_ref(match):
            ref_num = int(match.group(1))
            if ref_num <= len(urls):
                url = urls[ref_num - 1]
                return f'\\href{{{url}}}{{[{ref_num}]}}'
            return match.group(0)
            
        return re.sub(ref_pattern, replace_ref, text)
    
    def convert_to_link(self, name, url):
        if url is None or url == "":
            return name
        return f"\\href{{{url}}}{{{name}}}"

    def run(self, analysis: CompanyAnalysis) -> bytes:
        analys = self.format_pitch_deck_evaluation(analysis.pitch_deck_quality)
        analys_qa = self.format_pitch_deck_qa(analysis.pitch_deck_qa)

        with open("./data/review_template.tex", "r") as f:
            latex_template = f.read()

        data = {
            "company_name": self.sanitize_latex(analysis.company_name),
            "tagline": self.sanitize_latex(analysis.tagline),
            "recommendation": self.sanitize_latex(analysis.recommendation),
            "decision_tree": self.sanitize_latex(analysis.decision_tree),
            "tree_reasoning": self.sanitize_latex(analysis.tree_reasoning),
            "bill_gurley_analysis": [self.sanitize_latex(i) for i in analysis.bill_gurley_analysis],
            "bill_gurley_score": analysis.bill_gurley_score,
            "pre_parade": self.sanitize_latex(analysis.pre_parade),
            "pre_mortem": self.sanitize_latex(analysis.pre_mortem),
            "basics": {
                "product_live": self.sanitize_latex(analysis.basics.product_live),
                "product_type": self.sanitize_latex(analysis.basics.product_type),
                "categories": self.sanitize_latex(", ".join(analysis.basics.categories)),
                "business_model": self.sanitize_latex(analysis.basics.business_model),
                "revenue_model": self.sanitize_latex(analysis.basics.revenue_model),
                "investment_round": self.sanitize_latex(analysis.basics.investment_round),
                "industries": self.sanitize_latex(", ".join(analysis.basics.industries)),
                "geography": self.sanitize_latex(analysis.basics.geography),
            },
            "team": [{ "name": self.sanitize_latex(founder.name), "profile_url": self.sanitize_latex(founder.profile_url), "profile_url_latex": self.convert_to_link("LinkedIn", founder.profile_url), "profile_info": self.sanitize_latex(founder.profile_info) } for founder in analysis.team],
            "problem": self.sanitize_latex(analysis.problem),
            "solution": self.sanitize_latex(analysis.solution),
            "traction": self.sanitize_latex(analysis.traction),
            "investment_multiplier": self.sanitize_latex(analysis.investment_multiplier),
            "market": {
                "tam": self.sanitize_latex(analysis.market.TAM),
                "sam": self.sanitize_latex(analysis.market.SAM),
                "som": self.sanitize_latex(analysis.market.SOM),
                "sources": [{ "latex": self.convert_to_link(source.name, source.url) } for source in analysis.market.sources]
            },
            "similar_companies": [{
                "website_latex": self.convert_to_link(company.name, company.website),
                "website": self.sanitize_latex(company.website),
                "name": self.sanitize_latex(company.name),
                "info": self.sanitize_latex(company.info),
                "recent_news": {
                    "news": [n for n in [self.add_references(self.sanitize_latex(news), company.recent_news.urls) for news in company.recent_news.news] if n != "None"],
                }
            } for company in analysis.similar_companies],
            "recent_news": {
                "news": [n for n in [self.add_references(self.sanitize_latex(news), analysis.recent_news.urls) for news in analysis.recent_news.news] if n != "None"],
            },
            "pitch_deck_quality": self.sanitize_latex(analys),
            "pitch_deck_qa": self.sanitize_latex(analys_qa),
            "defensibility_analysis": self.sanitize_latex(analysis.defensibility_analysis),
            "timing": self.sanitize_latex(analysis.timing),
            "terms": self.sanitize_latex(analysis.terms),
        }

        template = Template(latex_template)
        rendered_latex = template.render(data)
        print(rendered_latex)

        pdfl = pdflatex.PDFLaTeX.from_binarystring(rendered_latex.encode(), "filename")

        pdf, log, completed_process = pdfl.create_pdf(keep_pdf_file=True, keep_log_file=False)

        return pdf
