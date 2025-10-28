from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
import requests
import os
from dotenv import load_dotenv


load_dotenv()

RAPID_API_KEY = os.getenv('RAPID_API_KEY')

model = AzureChatOpenAI(
    azure_deployment="gpt-4o",
    api_version="2023-08-01-preview",
)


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


def get_linkedin_profile(profile_url: str) -> str:
    """
    Tool for viewing linkedin profile using linkedin url
    """
    url = "https://linkedin-api8.p.rapidapi.com/get-profile-data-by-url"
    querystring = {"url": profile_url}
    headers = {
        "x-rapidapi-key": RAPID_API_KEY,
        "x-rapidapi-host": "linkedin-api8.p.rapidapi.com"
    }
    response = requests.get(url, headers=headers, params=querystring)
    return response.json()


def get_founder_types(profile_data: str):
    prompt = f"""
You are given a linkedin profile of company founder.

Based on the founder's profile, tell me which of the following founder types apply:
Repeat founder, Technical Founder, Commercial Founder, First-Time Founder, Solo Founder, Operator Founder, Product Founder, Sales Founder, Marketing Founder, Design Founder, Influencer Founder

Just list the types of founders that apply. The list must be in one line and comma separated. Don't include anything else in your response.

<linkedin-profile>
{profile_data}
</linkedin-profile>
"""
    founder_types = model.invoke([HumanMessage(prompt)]).content.split(",")
    founder_types = [ft.strip() for ft in founder_types]
    return founder_types


def find_profile_by_url(profile_url: str):
    profile = get_linkedin_profile(profile_url)
    return profile_url, get_founder_types(profile)


def find_profile(name: str, company: str):
    search_result = search_linkedin(name + " " + company)
    profiles = search_result.get('data', {}).get('items', [])

    if not profiles:
        search_result = search_linkedin(name)
        profiles = search_result.get('data', {}).get('items', [])

    profile_urls = [profile['profileURL'] for profile in profiles if profile.get('profileURL', None)]
    for profile_url in profile_urls:
        print(f"Analyzing: {profile_url}")
        profile = get_linkedin_profile(profile_url)
        positions = profile.get('position', [])
        company_names = [position['companyName'] for position in positions if position.get('companyName', None)]
        for company_name in company_names:
            if company in company_name:
                founder_types = get_founder_types(profile)
                return profile_url, founder_types

    return None, []


print(find_profile("Thomas Dufour", "ElleQuant"))