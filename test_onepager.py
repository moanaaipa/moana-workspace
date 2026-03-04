#!/usr/bin/env python3
"""
Test script for the one-pager feature.
Run: python test_onepager.py <path_to_pitch_deck.pdf>
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# IMPORTANT: Patch OpenAI to Gemini BEFORE importing analysis modules
from src.core.patch_for_gemini import patch_openai_to_gemini
patch_openai_to_gemini()

from dotenv import load_dotenv
load_dotenv()

def test_full_pipeline(pdf_path: str):
    """Test the full pipeline with a real PDF."""
    print(f"\n{'='*60}")
    print(f"Testing full pipeline with: {pdf_path}")
    print(f"{'='*60}\n")

    from src.analysis.process import ProcessDeckFileBytes

    # Read the PDF file
    with open(pdf_path, 'rb') as f:
        file_bytes = f.read()

    print(f"File size: {len(file_bytes)} bytes")

    # Process the deck
    graph = ProcessDeckFileBytes()
    result = graph.run(file_bytes=file_bytes, file_id='test_123')

    if result is None:
        print("ERROR: Processing failed!")
        return

    print(f"\nCompany name: {result['company_name']}")

    # Save the one-pager
    one_pager = result['one_pager']
    if one_pager:
        one_pager_path = f"test_onepager_{result['company_name'].replace(' ', '_')}.pdf"
        with open(one_pager_path, 'wb') as f:
            f.write(one_pager)
        print(f"One-pager saved to: {one_pager_path}")
        print(f"One-pager size: {len(one_pager)} bytes")
        print(f"One-pager is PDF: {one_pager[:4] == b'%PDF'}")

    # Save the full report
    full_report = result['full_report']
    if full_report:
        full_report_path = f"test_fullreport_{result['company_name'].replace(' ', '_')}.pdf"
        with open(full_report_path, 'wb') as f:
            f.write(full_report)
        print(f"Full report saved to: {full_report_path}")
        print(f"Full report size: {len(full_report)} bytes")
        print(f"Full report is PDF: {full_report[:4] == b'%PDF'}")

    print(f"\n{'='*60}")
    print("Test completed successfully!")
    print(f"{'='*60}\n")


def test_onepager_node_only():
    """Test only the OnePagerToPDFNode with mock data."""
    print(f"\n{'='*60}")
    print("Testing OnePagerToPDFNode with mock data")
    print(f"{'='*60}\n")

    from src.analysis.to_onepager import OnePagerToPDFNode
    from src.analysis.models import CompanyAnalysis, Basics, MarketSize, Source, Founder, RecentNews, SimilarCompany
    from src.analysis.yc_analysis import PitchDeckEvaluation, CriterionEvaluation
    from src.analysis.yc_applicant_qa import PitchDeckAnswers

    # Create mock YC evaluation
    def make_criterion(score, feedback):
        return CriterionEvaluation(score=score, feedback=feedback)

    mock_evaluation = PitchDeckEvaluation(
        purpose_and_clarity=make_criterion(8, "Clear and concise pitch with well-defined goals."),
        problem_statement=make_criterion(7, "Problem is well articulated from customer perspective."),
        solution_overview=make_criterion(6, "Solution addresses the problem but could be more specific."),
        traction_and_evidence=make_criterion(5, "Some traction shown but needs more data."),
        market_opportunity=make_criterion(7, "Large addressable market with growth potential."),
        competitive_advantage=make_criterion(4, "Competitive moat is not clearly defined."),
        vision_and_future_potential=make_criterion(8, "Ambitious vision with clear path to scale."),
        team_strength=make_criterion(6, "Team has relevant experience but could be stronger."),
        use_of_funds=make_criterion(5, "Fund allocation is reasonable but vague."),
        design_and_presentation=make_criterion(7, "Well-designed slides with good visual hierarchy."),
        total_score=63,
        strengths="Strong vision, clear problem statement, good market opportunity.",
        weaknesses="Weak competitive moat, limited traction evidence.",
        recommendations="Focus on building defensibility and showing more traction metrics."
    )

    # Create mock Q&A
    mock_qa = PitchDeckAnswers(
        q1_founders_technical_work="Yes, founders are technical and built the MVP.",
        q2_looking_for_cofounder="No",
        q3_company_product="AI-powered analytics platform for e-commerce.",
        q4_location_plan="San Francisco, USA",
        q5_progress_stage="Beta with paying customers",
        q6_time_invested="18 months full-time",
        q7_tech_stack="Python, React, PostgreSQL, AWS",
        q8_users="500 active users, 50 paying customers",
        q9_revenue="$15K MRR",
        q10_pivot="No major pivots",
        q11_incubators="None yet",
        q12_why_this_idea="Founders experienced this problem firsthand.",
        q13_competitors="Mixpanel, Amplitude, but focused on e-commerce",
        q14_monetization="SaaS subscription model",
        q15_category="B2B SaaS / Analytics",
        q16_legal_entity="Delaware C-Corp",
        q17_investment_taken="$200K from angels",
        q18_fundraising_status="Raising $1.5M seed round"
    )

    # Create mock analysis
    mock_analysis = CompanyAnalysis(
        company_name="TestStartup AI",
        tagline="AI-powered analytics for e-commerce growth",
        recommendation="Consider investing at a reasonable valuation. Strong team and vision, but needs to prove competitive moat.",
        decision_tree="Interested - proceed to due diligence",
        tree_reasoning="The company shows promise with good market timing and a capable team.",
        bill_gurley_analysis=[
            "New experience vs status quo: 7/10 - Significant improvement over existing tools",
            "Complexity of supplier aggregation: 6/10 - Moderate complexity",
            "Fragmented supplier base: 5/10 - Some fragmentation exists",
        ],
        bill_gurley_score=6.0,
        pre_parade="Strong technical team with domain expertise. Growing market for e-commerce analytics. AI capabilities provide differentiation.",
        pre_mortem="Competition from well-funded players. Need to establish clear competitive moat. Customer acquisition costs may be high.",
        basics=Basics(
            product_live="Yes",
            product_type="Software",
            categories=["Analytics", "E-commerce", "AI"],
            business_model="B2B",
            revenue_model=["Subscription"],
            investment_round="Seed",
            industries=["Technology", "E-commerce"],
            geography=["Americas"]
        ),
        team=[
            Founder(name="John Doe", profile_url="https://linkedin.com/in/johndoe", profile_info="Ex-Google, 10 years in analytics"),
            Founder(name="Jane Smith", profile_url="https://linkedin.com/in/janesmith", profile_info="Ex-Shopify, e-commerce expert"),
        ],
        problem="E-commerce businesses struggle to understand customer behavior and optimize their stores due to fragmented data and complex analytics tools.",
        solution="An AI-powered platform that automatically analyzes e-commerce data and provides actionable insights in plain English.",
        traction="500 active users, 50 paying customers, $15K MRR with 20% month-over-month growth.",
        investment_multiplier="10-15x potential return over 5-7 years based on market size and growth trajectory.",
        market=MarketSize(
            TAM="$50B global analytics market",
            SAM="$10B e-commerce analytics segment",
            SOM="$500M addressable in first 3 years",
            sources=[Source(name="Gartner", url="https://gartner.com")]
        ),
        similar_companies=[
            SimilarCompany(
                name="Mixpanel",
                website="https://mixpanel.com",
                info="Product analytics platform, raised $77M",
                recent_news=RecentNews(news=["Launched new AI features"], urls=["https://example.com"])
            )
        ],
        recent_news=RecentNews(news=["Company launched beta"], urls=["https://example.com"]),
        pitch_deck_quality=mock_evaluation,
        pitch_deck_qa=mock_qa,
        defensibility_analysis="Limited defensibility currently. Need to build data moat and network effects.",
        timing="Good timing - e-commerce growth accelerating and AI tools becoming mainstream.",
        terms="Seeking $1.5M at $8M pre-money valuation. 18-month runway."
    )

    # Generate one-pager
    node = OnePagerToPDFNode()
    pdf_bytes = node.run(mock_analysis, logo_base64=None)

    # Save result
    output_path = "test_onepager_mock.pdf"
    with open(output_path, 'wb') as f:
        f.write(pdf_bytes)

    is_pdf = pdf_bytes[:4] == b'%PDF'
    print(f"Output saved to: {output_path}")
    print(f"Output size: {len(pdf_bytes)} bytes")
    print(f"Is valid PDF: {is_pdf}")

    if not is_pdf:
        print("\nNote: Output is text (LaTeX not available). First 500 chars:")
        print(pdf_bytes[:500].decode('utf-8'))

    print(f"\n{'='*60}")
    print("Test completed!")
    print(f"{'='*60}\n")


def test_logo_extraction(pdf_path: str):
    """Test logo extraction from a PDF."""
    print(f"\n{'='*60}")
    print(f"Testing logo extraction from: {pdf_path}")
    print(f"{'='*60}\n")

    from src.parsers.pdf_as_image_parser import PdfAsImageParser
    import base64

    with open(pdf_path, 'rb') as f:
        pdf_bytes = f.read()

    logo_base64 = PdfAsImageParser.extract_logo_from_first_page(pdf_bytes)

    if logo_base64:
        # Save the extracted logo
        logo_bytes = base64.b64decode(logo_base64)
        logo_path = "test_extracted_logo.png"
        with open(logo_path, 'wb') as f:
            f.write(logo_bytes)
        print(f"Logo extracted and saved to: {logo_path}")
        print(f"Logo size: {len(logo_bytes)} bytes")
    else:
        print("No logo extracted (or extraction failed)")

    print(f"\n{'='*60}")
    print("Test completed!")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python test_onepager.py mock              - Test with mock data (no API calls)")
        print("  python test_onepager.py <path.pdf>        - Test full pipeline with real PDF")
        print("  python test_onepager.py logo <path.pdf>   - Test logo extraction only")
        sys.exit(1)

    if sys.argv[1] == "mock":
        test_onepager_node_only()
    elif sys.argv[1] == "logo" and len(sys.argv) > 2:
        test_logo_extraction(sys.argv[2])
    else:
        pdf_path = sys.argv[1]
        if not os.path.exists(pdf_path):
            print(f"Error: File not found: {pdf_path}")
            sys.exit(1)
        test_full_pipeline(pdf_path)
