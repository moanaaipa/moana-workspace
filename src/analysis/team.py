import os
from langchain_openai import ChatOpenAI  # Будет заменен на Gemini через patch
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage

from src.base import Graph, Node
from openai import OpenAI
from src.core.posthog_log import posthog_log as posthog
from pydantic import BaseModel, Field
from typing import List, Optional
from .models import Founder


class FounderResponse(BaseModel):
    name: str = Field(..., description="Name of the founder")
    role: Optional[str] = Field(None, description="Role of the founder in the company")
    linkedin_url: Optional[str] = Field(None, description="LinkedIn url of the founder if exists", alias="linkedin_profile_url")

    class Config:
        populate_by_name = True  # Allow both field name and alias


class CompanyFoundersResponse(BaseModel):
    company: str = Field(..., description="Name of the company that submitted the pitch deck")
    founders: List[FounderResponse] = Field(..., description="A list of founders of the company")


class FounderTypesResponse(BaseModel):
    founder_types: List[str] = Field(..., description="A list of applicable founder types")


class ReviewTeamNode(Node):

    node_name = "Reviewing team from pitch deck"
    profile_cache = {}


    def get_model(self):
        return ChatOpenAI(
            model='gpt-5',
            timeout=None,
            max_retries=0,
        )

    def search_linkedin(self, term: str) -> dict:
        # RapidAPI не используется
        self.log(f"⚠️  LinkedIn search disabled (no RapidAPI) for {term}")
        return {"data": []}


    def get_linkedin_profile(self, profile_url: str) -> dict:
        if profile_url in self.profile_cache:
            self.log(f"Getting profile from cache {profile_url}:\n{self.profile_cache[profile_url]}")
            return self.profile_cache[profile_url]

        # RapidAPI не используется, возвращаем пустой результат
        # Можно было бы использовать Gemini для поиска профиля, но это необязательно
        self.log(f"⚠️  LinkedIn profile fetch disabled (no RapidAPI) for {profile_url}")
        result = {"data": {}}
        self.profile_cache[profile_url] = result
        return result


    def get_founder_types(self, profile_data: dict) -> List[str]:
        prompt = f"""
You are given a linkedin profile of company founder.

Based on the founder's profile, tell me which of the following founder types apply:
Repeat founder, Technical Founder, Commercial Founder, First-Time Founder, Solo Founder, Operator Founder, Product Founder, Sales Founder, Marketing Founder, Design Founder, Influencer Founder

Just list the types of founders that apply. The list must be in one line and comma separated. Don't include anything else in your response.

<linkedin-profile>
{profile_data}
</linkedin-profile>
"""
        llm = self.get_model()
        llm = llm.with_structured_output(FounderTypesResponse)
        response: FounderTypesResponse = llm.invoke([HumanMessage(prompt)])
        return response.founder_types
    

    def find_profile_by_url(self, profile_url: str):
        profile = self.get_linkedin_profile(profile_url)
        return profile_url, self.get_founder_types(profile)


    def find_profile(self, name: str, company: str):
        search_result = self.search_linkedin(name + " " + company)
        try:
            profiles = search_result['data']['items']
        except:
            profiles = []
        profiles = [] if profiles is None else profiles

        if not profiles:
            search_result = self.search_linkedin(name)
            if search_result is None:
                return None, []
            try:
                profiles = search_result['data']['items']
            except:
                profiles = []
            profiles = [] if profiles is None else profiles

        profile_urls = [profile['profileURL'] for profile in profiles if profile.get('profileURL', None) is not None]
        for profile_url in profile_urls:
            profile = self.get_linkedin_profile(profile_url)
            try:
                positions = profile['position']
            except:
                positions = []
            positions = [] if positions is None else positions
            company_names = [position['companyName'] for position in positions if position.get('companyName', None) is not None]
            for company_name in company_names:
                if company.lower() in company_name.lower():
                    founder_types = self.get_founder_types(profile)
                    return profile_url, founder_types

        if len(profile_urls) > 0:
            self.log("Falling back to the first search result item")
            return self.find_profile_by_url(profile_urls[0])

        return None, []

    def run(self, content: str) -> List[Founder]:
        prompt = f"""
You are given a pitch deck. Your task is to extract the company name and founders' names, position in the company and linkedin profile urls.

<pitch-deck>
{content}
</pitch-deck>
"""
        llm = self.get_model()
        llm = llm.with_structured_output(CompanyFoundersResponse)
        response: CompanyFoundersResponse = llm.invoke([HumanMessage(prompt)])
        results = []
        for founder in response.founders:
            if founder.linkedin_url:
                profile_url, founder_types = self.find_profile_by_url(founder.linkedin_url)
            else:
                profile_url, founder_types = self.find_profile(founder.name, response.company)
            profile_str = ", ".join(founder_types)
            if founder.role:
                if profile_str == "":
                    profile_str = founder.role
                else:
                    profile_str = founder.role + ", " + profile_str
            results.append(Founder(name=founder.name, profile_url=profile_url, profile_info=profile_str))
        return results
