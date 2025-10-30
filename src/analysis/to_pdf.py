import os

# Добавляем LaTeX в PATH для pdflatex библиотеки
if "/Library/TeX/texbin" not in os.environ.get("PATH", ""):
    os.environ["PATH"] = f"/Library/TeX/texbin:{os.environ.get('PATH', '')}"

from langchain_openai import ChatOpenAI  # Будет заменен на Gemini через patch
import shutil
import subprocess
from jinja2 import Template
import pdflatex
from src.base import Graph, Node
from .models import CompanyAnalysis
from .yc_analysis import CriterionEvaluation, PitchDeckEvaluation
import re
from typing import List, Optional

from .yc_applicant_qa import PitchDeckAnswers


class ReviewToPDFNode(Node):

    node_name = "Building PDF review"

    def get_model(self):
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
                "revenue_model": self.sanitize_latex(", ".join(analysis.basics.revenue_model)),
                "investment_round": self.sanitize_latex(analysis.basics.investment_round),
                "industries": self.sanitize_latex(", ".join(analysis.basics.industries)),
                "geography": self.sanitize_latex(", ".join(analysis.basics.geography)),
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

        try:
            # Проверяем доступность pdflatex
            pdflatex_check = subprocess.run(['which', 'pdflatex'], capture_output=True, text=True)
            print(f"🔍 pdflatex path: {pdflatex_check.stdout.strip()}")

            if not pdflatex_check.stdout.strip():
                raise Exception("pdflatex not found in PATH")

            # Создаем PDF через библиотеку pdflatex
            import tempfile
            with tempfile.TemporaryDirectory() as tmpdir:
                tex_file = os.path.join(tmpdir, "document.tex")
                pdf_file = os.path.join(tmpdir, "document.pdf")

                # Записываем LaTeX файл
                with open(tex_file, 'w', encoding='utf-8') as f:
                    f.write(rendered_latex)

                print(f"📝 LaTeX file written to: {tex_file}")

                # Запускаем pdflatex напрямую (без декодирования вывода)
                result = subprocess.run(
                    ['pdflatex', '-interaction=nonstopmode', '-output-directory', tmpdir, tex_file],
                    capture_output=True,
                    timeout=60
                )

                print(f"🔧 pdflatex exit code: {result.returncode}")

                # Проверяем что PDF создан (exit code может быть 1 даже при успехе из-за warnings)
                if not os.path.exists(pdf_file):
                    # Пытаемся декодировать вывод с разными кодировками
                    try:
                        stderr = result.stderr.decode('utf-8', errors='replace')
                        stdout = result.stdout.decode('utf-8', errors='replace')
                    except:
                        stderr = str(result.stderr)
                        stdout = str(result.stdout)
                    print(f"❌ pdflatex stderr:\n{stderr}")
                    print(f"📄 pdflatex stdout (last 2000 chars):\n{stdout[-2000:]}")
                    raise Exception(f"PDF file not created at {pdf_file}")

                if result.returncode != 0:
                    print(f"⚠️  pdflatex had warnings (exit code {result.returncode}), but PDF was created")
                    try:
                        stdout = result.stdout.decode('utf-8', errors='replace')
                        print(f"📄 LaTeX warnings (last 500 chars):\n{stdout[-500:]}")
                    except:
                        print(f"📄 LaTeX warnings: (unable to decode output)")

                with open(pdf_file, 'rb') as f:
                    pdf = f.read()

                print(f"✅ PDF created successfully! Size: {len(pdf)} bytes")
                return pdf
        except Exception as e:
            print(f"⚠️  LaTeX недоступен: {e}")
            import traceback
            print(f"Traceback: {traceback.format_exc()}")
            print("📝 Создаю текстовый отчет...")
            # Fallback: создаем подробный текстовый отчет
            text_report = self._create_text_fallback(analysis)
            # Возвращаем как "PDF" (на самом деле текст)
            return text_report.encode('utf-8')

    def _create_text_fallback(self, analysis: CompanyAnalysis) -> str:
        """Создает текстовый отчет если LaTeX недоступен"""
        lines = [
            f"{'='*80}",
            f"INVESTMENT MEMORANDUM: {analysis.company_name}",
            f"{'='*80}",
            f"\nTagline: {analysis.tagline}\n",
            f"\n{'─'*80}",
            f"RECOMMENDATION",
            f"{'─'*80}",
            f"{analysis.recommendation}\n",
            f"\n{'─'*80}",
            f"DECISION TREE: {analysis.decision_tree}",
            f"{'─'*80}",
            f"{analysis.tree_reasoning}\n",
            f"\n{'─'*80}",
            f"BILL GURLEY ANALYSIS (Score: {analysis.bill_gurley_score}/10)",
            f"{'─'*80}",
        ]

        for i, factor in enumerate(analysis.bill_gurley_analysis, 1):
            lines.append(f"{i}. {factor}\n")

        lines.extend([
            f"\n{'─'*80}",
            f"PRE-PARADE ANALYSIS",
            f"{'─'*80}",
            f"{analysis.pre_parade}\n",
            f"\n{'─'*80}",
            f"PRE-MORTEM ANALYSIS",
            f"{'─'*80}",
            f"{analysis.pre_mortem}\n",
            f"\n{'─'*80}",
            f"COMPANY BASICS",
            f"{'─'*80}",
            f"Product Live: {analysis.basics.product_live}",
            f"Product Type: {analysis.basics.product_type}",
            f"Categories: {', '.join(analysis.basics.categories)}",
            f"Business Model: {analysis.basics.business_model}",
            f"Revenue Model: {', '.join(analysis.basics.revenue_model)}",
            f"Investment Round: {analysis.basics.investment_round}",
            f"Industries: {', '.join(analysis.basics.industries)}",
            f"Geography: {', '.join(analysis.basics.geography)}\n",
            f"\n{'─'*80}",
            f"TEAM",
            f"{'─'*80}",
        ])

        for founder in analysis.team:
            lines.append(f"• {founder.name}")
            if founder.profile_url:
                lines.append(f"  LinkedIn: {founder.profile_url}")
            if founder.profile_info:
                lines.append(f"  {founder.profile_info}")
            lines.append("")

        lines.extend([
            f"{'─'*80}",
            f"PROBLEM & SOLUTION",
            f"{'─'*80}",
            f"Problem: {analysis.problem}\n",
            f"Solution: {analysis.solution}\n",
            f"\n{'─'*80}",
            f"TRACTION",
            f"{'─'*80}",
            f"{analysis.traction}\n",
            f"\n{'─'*80}",
            f"MARKET SIZE",
            f"{'─'*80}",
            f"TAM: {analysis.market.TAM}",
            f"SAM: {analysis.market.SAM}",
            f"SOM: {analysis.market.SOM}\n",
            f"\n{'─'*80}",
            f"SIMILAR COMPANIES",
            f"{'─'*80}",
        ])

        for company in analysis.similar_companies:
            lines.append(f"\n• {company.name} ({company.website})")
            lines.append(f"  {company.info}")
            if company.recent_news.news:
                lines.append(f"  Recent News:")
                for news in company.recent_news.news:
                    lines.append(f"    - {news}")

        lines.extend([
            f"\n\n{'─'*80}",
            f"INVESTMENT TERMS",
            f"{'─'*80}",
            f"{analysis.terms}\n",
            f"\n{'='*80}",
            f"END OF REPORT",
            f"{'='*80}",
        ])

        return "\n".join(lines)
