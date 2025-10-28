"""
There are some system requirements for weasyprint and poppler-utils libs
"""


from pdf2image import convert_from_path, convert_from_bytes
from io import BytesIO
from openai import OpenAI
import base64
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from PIL import Image
from dotenv import load_dotenv
import tiktoken
import time
import os
import markdown
import requests
from pydantic import BaseModel, Field
from typing import List
from concurrent.futures import ThreadPoolExecutor


load_dotenv()

PPLX_API_KEY = os.getenv('PPLX_API_KEY')
RAPID_API_KEY = os.getenv('RAPID_API_KEY')

model = AzureChatOpenAI(
    azure_deployment="gpt-4o",
    api_version="2023-08-01-preview",
)

def get_image_markdown(image: Image.Image) -> str:
    buffered = BytesIO()
    image.save(buffered, format="png")
    image_data = base64.b64encode(buffered.getvalue()).decode('utf-8')
    message = HumanMessage(
        content=[
            {"type": "text", "text": "Convert this image to markdown. Don't wrap your answer in ``` block. Don't mention anything about the original image. Don't add a url to the image."},
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{image_data}"},
            },
        ],
    )
    response = model.invoke([message])
    return response.content


def process_pdf(pdf_path: str):
    images = convert_from_path(pdf_path, dpi=300, fmt="png")
    print(f"{pdf_path} has been converted to images.")

    encoding = tiktoken.get_encoding("cl100k_base")
    def get_number_of_tokens(text):
        return len(encoding.encode(text))
    
    pages = []
    with ThreadPoolExecutor(max_workers=4) as executor:
        def process_image(args):
            idx, image = args
            markdown = get_image_markdown(image)
            text = f"Page {idx + 1}\n{markdown}"
            token_cnt = get_number_of_tokens(text)
            if token_cnt >= 128000:
                raise NotImplementedError
            return (text, token_cnt)
        pages = list(executor.map(process_image, enumerate(images)))
    print("Converted images to markdown")

    def chunk_pages(pages, token_limit=100000):
        results = []
        current_pages = []
        current_token_cnt = 0
        
        for page, token_cnt in pages:
            if current_token_cnt + token_cnt <= token_limit:
                current_pages.append(page)
                current_token_cnt += token_cnt
            else:
                if current_pages:
                    results.append("\n\n".join(current_pages))
                current_pages = [page]
                current_token_cnt = token_cnt
        
        if current_pages:
            results.append("\n\n".join(current_pages))
            
        return results
    
    results = chunk_pages(pages)
    print(f"Splitted the deck into {len(results)}")
    responses = []
    for result in results:
        prompt = f"""
Fill in the following paragraphs using the following pitch deck. In case some of the data is missing in the deck just say so. Only include the info from the pitch deck.
<paragraphs>
1. Product Type (What do they sell?): Software, Hardware, Services, Goods
2. Business Model (Who do they sell to?): B2B, B2C, B2B2C, B2G
3. Revenue Model (How do they get paid?): Advertisement, AR/AP Financing, Asset management, Commission Fee, Direct to Consumer, E-Commerce, Lease, Marketplace, Subscription, Transaction Fee, Usage-Based
4. Round (When do you want to invest?): Pre-Seed, Seed, Series A, Series B, Series C.
5. Industries (List all industries where the startup is in)
6. Geography (List all countries where the startup operates)
7. Team: info about founders (education, previous work experience, linkedin urls). What type of founder: first time founder, repeat founder, technical founder, commercial founder
8. Problem (What is this startup trying to solve?)
9. Solution (How are they trying to solve the problem?)
10. Traction (Milestones achieved to date)
11. Investment multiplier. Calculate potential investment multiplier based on provided information. Calculate only if you have all the necessary data.
12. Opportunity Size (TAM based on industry, model and customer vertical). TAM calculation.
13. Similar Companies.
14. Your assesment of pitch deck quality
15. Tailored Memo in the following format:
Defensibility Analysis: Evaluate the startup's competitive moat. Consider intellectual property, market position, unique technology, and barriers to entry.
Team: Assess the team's background, expertise, and relevant experience. Highlight any notable achievements, industry experience, or prior startup success.
Traction: Examine the startup's market traction. Look for growth metrics, user engagement, revenue, and partnerships. Compare these metrics to industry standards.
Technology: Analyze the innovation and scalability of the startup's technology. Evaluate its uniqueness, technical feasibility, and potential for disruption.
Timing: Discuss the market timing for the startup's product or service. Consider market trends, consumer readiness, and competitive landscape.
Terms: Review the proposed investment terms. Analyze valuation, equity offered, use of funds, and exit strategies.
Summary of Pros and Cons: Provide a balanced view. Highlight strengths like market opportunity, team capability, and innovative technology. Address concerns such as market competition, execution risk, and financial projections.
Opinionated Suggestion for Next Steps: Based on the analysis, recommend whether to proceed with further due diligence, negotiate terms, or pass on the opportunity. Include rationale for the recommendation.
Ensure the analysis is concise, data-driven, and provides a clear understanding of the startup's potential and risks.
</paragraphs>
<pitch-deck>
{result}
</pitch-deck>
"""
        message = HumanMessage(prompt)
        responses.append(model.invoke([message]).content)

    print("Read all pages of the pitch deck")
    all_responses = [f"<response>\n{r}\n</response>" for r in responses]
    all_responses = "\n".join(all_responses)
    prompt = f"""
You are given analysis of multiple agents who read different parts of one pitch deck. Your job is to combine their answers into the following paragraphs. 
You have to list all paragraphs. Don't include text like 'Here is the combined result' or wrappers at the beginning.
If "Opportunity Size" and "Similar Companies" paragraphs are missing in the analysis use search_web tool to get this data from the internet. You shouldn't use the company name from the pitch deck in your search terms because the company is probably now well known. Always include sources in your response if you found information using search_web tool.
Add linkedin urls to the team info. Use search_linkedin and get_linkedin_profile tools. For example, search founder's name on linkedin using search_linkedin tool, then view profiles from the search result using get_linkedin_profile tool, find matching profile (you can look for the company name in their work experience) and add the matching profile link in your response.
<paragraphs>
1. Product Type (What do they sell?): Software, Hardware, Services, Goods
2. Business Model (Who do they sell to?): B2B, B2C, B2B2C, B2G
3. Revenue Model (How do they get paid?): Advertisement, AR/AP Financing, Asset management, Commission Fee, Direct to Consumer, E-Commerce, Lease, Marketplace, Subscription, Transaction Fee, Usage-Based
4. Round (When do you want to invest?): Pre-Seed, Seed, Series A, Series B, Series C.
5. Industries (List all industries where the startup is in)
6. Geography (List all countries where the startup operates)
7. Team: info about founders (education, previous work experience, linkedin urls). What type of founder: first time founder, repeat founder, technical founder, commercial founder
8. Problem (What is this startup trying to solve?)
9. Solution (How are they trying to solve the problem?)
10. Traction (Milestones achieved to date)
11. Investment multiplier. Calculate potential investment multiplier based on provided information. Calculate only if you have all the necessary data.
12. Opportunity Size (TAM based on industry, model and customer vertical). TAM calculation.
13. Similar Companies (at this stage of investment and similar investment multiple). Also include recent news about similar companies.
14. Your assesment of pitch deck quality
15. Tailored Memo in the following format:
Defensibility Analysis: Evaluate the startup's competitive moat. Consider intellectual property, market position, unique technology, and barriers to entry.
Team: Assess the team's background, expertise, and relevant experience. Highlight any notable achievements, industry experience, or prior startup success.
Traction: Examine the startup's market traction. Look for growth metrics, user engagement, revenue, and partnerships. Compare these metrics to industry standards.
Technology: Analyze the innovation and scalability of the startup's technology. Evaluate its uniqueness, technical feasibility, and potential for disruption.
Timing: Discuss the market timing for the startup's product or service. Consider market trends, consumer readiness, and competitive landscape.
Terms: Review the proposed investment terms. Analyze valuation, equity offered, use of funds, and exit strategies.
Summary of Pros and Cons: Provide a balanced view. Highlight strengths like market opportunity, team capability, and innovative technology. Address concerns such as market competition, execution risk, and financial projections.
Opinionated Suggestion for Next Steps: Based on the analysis, recommend whether to proceed with further due diligence, negotiate terms, or pass on the opportunity. Include rationale for the recommendation.
Ensure the analysis is concise, data-driven, and provides a clear understanding of the startup's potential and risks.
</paragraphs>
<analysis>
{all_responses}
</analysis>
"""
    
    @tool
    def search_web(term: str) -> str:
        """
        Tool for searching the web.
        """
        messages = [
            {   
                "role": "user",
                "content": term,
            },
        ]
        client = OpenAI(api_key=PPLX_API_KEY, base_url="https://api.perplexity.ai")

        response = client.chat.completions.create(
            model="sonar-pro",
            messages=messages,
        )
        content = response.choices[0].message.content
        citations = []
        for idx, citation in enumerate(response.citations):
            citations.append(f"[{idx + 1}] {citation}")
        citations = "\n".join(citations)
        return f"{content}\nSources:\n{citations}"
    
    @tool
    def search_linkedin(term: str) -> str:
        """
        Tool for searching linkedin profiles
        """
        url = "https://linkedin-api8.p.rapidapi.com/search-people"
        querystring = {"keywords": term}
        headers = {
            "x-rapidapi-key": RAPID_API_KEY,
            "x-rapidapi-host": "linkedin-api8.p.rapidapi.com"
        }
        response = requests.get(url, headers=headers, params=querystring)
        return response.json()
    
    @tool
    def get_linkedin_profile(url: str) -> str:
        """
        Tool for viewing linkedin profile using linkedin url
        """
        url = "https://linkedin-api8.p.rapidapi.com/get-profile-data-by-url"
        querystring = {"url": url}
        headers = {
            "x-rapidapi-key": RAPID_API_KEY,
            "x-rapidapi-host": "linkedin-api8.p.rapidapi.com"
        }
        response = requests.get(url, headers=headers, params=querystring)
        return response.json()
    
    tools = [search_web, search_linkedin, get_linkedin_profile]
    model_with_tools = model.bind_tools(tools)
    messages = [HumanMessage(prompt)]

    report = None
    for _ in range(20):
        ai_msg: AIMessage = model_with_tools.invoke(messages)
        messages.append(ai_msg)

        if not ai_msg.tool_calls:
            report = ai_msg.content
            break

        for tool_call in ai_msg.tool_calls:
            selected_tool = None
            for cond_tool in tools:
                if cond_tool.name == tool_call["name"].lower():
                    selected_tool = cond_tool
                    break
            if not selected_tool:
                raise ValueError(f"Tool {tool_call['name']} not found")
            tool_msg = selected_tool.invoke(tool_call)
            messages.append(tool_msg)

    prompt = f"""
Prettify the following text, add an emoji to section titles, keep all urls, and make the text clean and concise. 
Respond only with updated text. Don't include anything else like 'Here is the updated text' or wrappers.
<text>
{report}
</text>

Format each section like this:
### <emoji and title in large text>
##### <child paragraph title if there is>
<one or more paragraphs>
"""
    pretty_report = model.invoke([HumanMessage(prompt)]).content
    return pretty_report


start_time = time.time()

os.makedirs("output", exist_ok=True)

pdf_files = [(os.path.join("input", f), os.path.join("output", f.replace(".pdf", ".md"))) for f in os.listdir("input") if f.endswith(".pdf")]
with ThreadPoolExecutor(max_workers=4) as executor:
    def process_file(paths):
        input_path, output_path = paths
        report = process_pdf(input_path)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"Report was saved for {os.path.basename(input_path)}")
        
    list(executor.map(process_file, pdf_files))

end_time = time.time()
print(f"Processing took {end_time - start_time:.2f} seconds")
