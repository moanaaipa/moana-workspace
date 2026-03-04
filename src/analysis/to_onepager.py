import os
import re
import subprocess
import tempfile
from typing import List, Optional, Dict, Any

from jinja2 import Template

from src.base import Node
from .models import (
    CompanyAnalysis,
    OnePagerData,
    TrafficLightColor,
    TrafficLightIndicator,
    VerdictType,
)


class OnePagerToPDFNode(Node):
    """Generate a one-page executive summary PDF from CompanyAnalysis."""

    node_name = "Building One-Pager PDF"

    # Consolidated 5 key scores (from 10 YC criteria)
    # Format: (consolidated_name, [(attr_name, weight), ...])
    CONSOLIDATED_SCORES = [
        ("Problem-Solution", [("problem_statement", 0.5), ("solution_overview", 0.5)]),
        ("Market", [("market_opportunity", 1.0)]),
        ("Traction", [("traction_and_evidence", 1.0)]),
        ("Team", [("team_strength", 1.0)]),
        ("Defensibility", [("competitive_advantage", 0.5), ("vision_and_future_potential", 0.5)]),
    ]

    # Red flag messages for low-scoring criteria
    RED_FLAG_MESSAGES = {
        "traction_and_evidence": "Weak or no traction evidence",
        "team_strength": "Team lacks relevant experience",
        "market_opportunity": "Unclear or small market opportunity",
        "competitive_advantage": "No clear competitive moat",
        "problem_statement": "Problem not well-defined",
        "solution_overview": "Solution unclear or weak",
    }

    # Key due diligence questions based on weak areas
    DUE_DILIGENCE_QUESTIONS = {
        "traction_and_evidence": "What are the specific revenue/user metrics for the last 6 months?",
        "team_strength": "What is the founders' relevant domain experience?",
        "market_opportunity": "What is the realistic serviceable market size?",
        "competitive_advantage": "What prevents competitors from replicating this?",
        "use_of_funds": "How will funds be allocated across hiring, product, and growth?",
    }

    def get_traffic_light_color(self, score: float) -> str:
        """Map score to traffic light color."""
        if score >= 7:
            return "green"
        elif score >= 4:
            return "yellow"
        else:
            return "red"

    def determine_verdict(self, analysis: CompanyAnalysis) -> VerdictType:
        """Determine investment verdict based on score and decision tree."""
        total_score = analysis.pitch_deck_quality.total_score
        decision = analysis.decision_tree.lower()

        if total_score >= 70 and "interested" in decision:
            return VerdictType.INVEST
        elif total_score >= 50:
            return VerdictType.MAYBE
        else:
            return VerdictType.PASS

    def condense_text(self, text: str, max_sentences: int = 2) -> str:
        """Condense text to max_sentences."""
        if not text:
            return ""
        # Split by sentence-ending punctuation
        sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        condensed = ' '.join(sentences[:max_sentences])
        # Ensure it ends with proper punctuation
        if condensed and condensed[-1] not in '.!?':
            condensed += '.'
        return condensed

    def extract_red_flags(self, analysis: CompanyAnalysis) -> List[str]:
        """Extract red flags from low-scoring criteria (score <= 3)."""
        red_flags = []
        evaluation = analysis.pitch_deck_quality

        for attr_name, message in self.RED_FLAG_MESSAGES.items():
            criterion = getattr(evaluation, attr_name, None)
            if criterion and criterion.score <= 3:
                red_flags.append(message)

        return red_flags

    def build_key_scores(self, analysis: CompanyAnalysis) -> List[Dict[str, Any]]:
        """Build 5 consolidated key scores from YC criteria."""
        key_scores = []
        evaluation = analysis.pitch_deck_quality

        for name, criteria_weights in self.CONSOLIDATED_SCORES:
            total_weight = 0
            weighted_score = 0
            notes = []

            for attr_name, weight in criteria_weights:
                criterion = getattr(evaluation, attr_name, None)
                if criterion:
                    weighted_score += criterion.score * weight
                    total_weight += weight
                    if criterion.feedback:
                        notes.append(self.condense_text(criterion.feedback, 1))

            if total_weight > 0:
                final_score = round(weighted_score / total_weight)
                key_scores.append({
                    "name": name,
                    "value": final_score,
                    "color": self.get_traffic_light_color(final_score),
                    "note": notes[0] if notes else "",
                })

        return key_scores

    def extract_traction_metrics(self, analysis: CompanyAnalysis) -> List[str]:
        """Extract traction as bullet points."""
        metrics = []
        traction_text = analysis.traction

        if not traction_text:
            return ["No traction data provided"]

        # Try to extract key metrics using patterns
        # Look for numbers, percentages, money values
        sentences = re.split(r'[.;]', traction_text)

        for sentence in sentences[:5]:
            sentence = sentence.strip()
            if len(sentence) > 10:
                # Condense each metric to one short statement
                condensed = self.condense_text(sentence, 1)
                if condensed:
                    metrics.append(condensed)

        # If no metrics found, just use condensed traction text
        if not metrics:
            metrics = [self.condense_text(traction_text, 2)]

        return metrics[:4]  # Max 4 bullet points

    def build_team_summary(self, analysis: CompanyAnalysis) -> str:
        """Build team summary, handling None values."""
        if not analysis.team:
            return "Team information not provided in the pitch deck."

        founders = []
        for f in analysis.team[:3]:
            if f.name and f.name.lower() not in ['none', 'n/a', '']:
                name = f.name
                if f.profile_info:
                    # Extract key credential
                    info = self.condense_text(f.profile_info, 1)
                    founders.append(f"{name} ({info})")
                else:
                    founders.append(name)

        if not founders:
            return "Founder details not clearly specified in the deck."

        return ", ".join(founders)

    def generate_investment_thesis(self, analysis: CompanyAnalysis) -> str:
        """Generate a compelling investment thesis statement."""
        # Use recommendation as base, but make it thesis-like
        recommendation = analysis.recommendation

        # Try to extract the core thesis
        if recommendation:
            # Remove "I recommend" type phrases
            thesis = re.sub(r'^(I recommend|We recommend|Recommendation:)\s*', '', recommendation, flags=re.IGNORECASE)
            thesis = self.condense_text(thesis, 2)
            return thesis

        # Fallback: construct from other data
        return f"{analysis.company_name} addresses {self.condense_text(analysis.problem, 1)} with {self.condense_text(analysis.solution, 1)}"

    def generate_key_questions(self, analysis: CompanyAnalysis) -> List[str]:
        """Generate key due diligence questions based on weak areas."""
        questions = []
        evaluation = analysis.pitch_deck_quality

        for attr_name, question in self.DUE_DILIGENCE_QUESTIONS.items():
            criterion = getattr(evaluation, attr_name, None)
            if criterion and criterion.score <= 5:
                questions.append(question)
                if len(questions) >= 3:
                    break

        # Always add a general question if we have space
        if len(questions) < 3:
            questions.append("What is the path to profitability?")

        return questions[:3]

    def build_stage_info(self, analysis: CompanyAnalysis) -> str:
        """Build stage info line for header."""
        basics = analysis.basics
        parts = []

        if basics.investment_round:
            parts.append(basics.investment_round)
        if basics.business_model:
            parts.append(basics.business_model)
        if basics.industries:
            parts.append(basics.industries[0])

        return " | ".join(parts) if parts else "Early Stage Startup"

    def build_ask_summary(self, analysis: CompanyAnalysis) -> str:
        """Build the ask summary from terms."""
        if analysis.terms:
            return self.condense_text(analysis.terms, 2)
        return "Investment terms not specified in the pitch deck."

    def sanitize_latex(self, text: str) -> str:
        """Escape special LaTeX characters."""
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
        regex = re.compile(
            '|'.join(re.escape(str(key)) for key in sorted(conv.keys(), key=lambda item: -len(item)))
        )
        return regex.sub(lambda match: conv[match.group()], text)

    def run(self, analysis: CompanyAnalysis, logo_base64: Optional[str] = None) -> bytes:
        """Generate one-pager PDF from CompanyAnalysis."""

        # Build all data for template
        verdict = self.determine_verdict(analysis)
        total_score = analysis.pitch_deck_quality.total_score

        # Verdict reasoning
        verdict_reasoning = self.condense_text(analysis.recommendation, 2)

        # Prepare data for template
        data = {
            "company_name": self.sanitize_latex(analysis.company_name),
            "tagline": self.sanitize_latex(analysis.tagline),
            "stage_info": self.sanitize_latex(self.build_stage_info(analysis)),
            "investment_thesis": self.sanitize_latex(self.generate_investment_thesis(analysis)),
            "problem_summary": self.sanitize_latex(self.condense_text(analysis.problem, 1)),
            "solution_summary": self.sanitize_latex(self.condense_text(analysis.solution, 1)),
            "traction_metrics": [self.sanitize_latex(m) for m in self.extract_traction_metrics(analysis)],
            "team_summary": self.sanitize_latex(self.build_team_summary(analysis)),
            "ask_summary": self.sanitize_latex(self.build_ask_summary(analysis)),
            "total_score": total_score,
            "key_scores": [
                {
                    "name": self.sanitize_latex(s["name"]),
                    "value": s["value"],
                    "color": s["color"],
                    "note": self.sanitize_latex(s["note"]),
                }
                for s in self.build_key_scores(analysis)
            ],
            "verdict": verdict.value,
            "verdict_reasoning": self.sanitize_latex(verdict_reasoning),
            "red_flags": [self.sanitize_latex(f) for f in self.extract_red_flags(analysis)],
            "key_questions": [self.sanitize_latex(q) for q in self.generate_key_questions(analysis)],
        }

        # Load template
        with open("./data/onepager_template.tex", "r") as f:
            latex_template = f.read()

        # Render template
        template = Template(latex_template)
        rendered_latex = template.render(data)

        # Compile to PDF
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                tex_file = os.path.join(tmpdir, "onepager.tex")
                pdf_file = os.path.join(tmpdir, "onepager.pdf")

                # Write LaTeX file
                with open(tex_file, 'w', encoding='utf-8') as f:
                    f.write(rendered_latex)

                print(f"[OnePagerToPDFNode] LaTeX file written to: {tex_file}")

                # Run pdflatex
                result = subprocess.run(
                    ['pdflatex', '-interaction=nonstopmode', '-output-directory', tmpdir, tex_file],
                    capture_output=True,
                    timeout=60,
                    cwd=tmpdir,
                )

                print(f"[OnePagerToPDFNode] pdflatex exit code: {result.returncode}")

                if not os.path.exists(pdf_file):
                    stderr = result.stderr.decode('utf-8', errors='replace')
                    stdout = result.stdout.decode('utf-8', errors='replace')
                    print(f"[OnePagerToPDFNode] pdflatex stderr:\n{stderr}")
                    print(f"[OnePagerToPDFNode] pdflatex stdout (last 2000 chars):\n{stdout[-2000:]}")
                    raise Exception(f"PDF file not created at {pdf_file}")

                with open(pdf_file, 'rb') as f:
                    pdf = f.read()

                print(f"[OnePagerToPDFNode] One-pager PDF created! Size: {len(pdf)} bytes")
                return pdf

        except Exception as e:
            print(f"[OnePagerToPDFNode] Error creating PDF: {e}")
            import traceback
            print(f"Traceback: {traceback.format_exc()}")
            # Fallback: return text version
            return self._create_text_fallback(data).encode('utf-8')

    def _create_text_fallback(self, data: Dict[str, Any]) -> str:
        """Create text fallback if LaTeX fails."""
        lines = [
            "=" * 60,
            f"ONE-PAGER: {data['company_name']}",
            f"{data['tagline']}",
            f"{data['stage_info']}",
            "=" * 60,
            "",
            "INVESTMENT THESIS:",
            data['investment_thesis'],
            "",
            "THE OPPORTUNITY:",
            f"Problem: {data['problem_summary']}",
            f"Solution: {data['solution_summary']}",
            "",
            "TRACTION:",
        ]
        for m in data['traction_metrics']:
            lines.append(f"  - {m}")

        lines.extend([
            "",
            "TEAM:",
            data['team_summary'],
            "",
            "THE ASK:",
            data['ask_summary'],
            "",
            "-" * 60,
            f"OVERALL SCORE: {data['total_score']}/100",
            "",
            "KEY SCORES:",
        ])

        for s in data['key_scores']:
            color_emoji = {"green": "[+]", "yellow": "[~]", "red": "[-]"}.get(s["color"], "[ ]")
            lines.append(f"  {color_emoji} {s['name']}: {s['value']}/10 - {s['note']}")

        lines.extend([
            "",
            "-" * 60,
            f"VERDICT: {data['verdict']}",
            data['verdict_reasoning'],
        ])

        if data['red_flags']:
            lines.append("\nRED FLAGS:")
            for f in data['red_flags']:
                lines.append(f"  ! {f}")

        if data['key_questions']:
            lines.append("\nKEY QUESTIONS:")
            for q in data['key_questions']:
                lines.append(f"  ? {q}")

        lines.append("\n" + "=" * 60)
        return "\n".join(lines)
