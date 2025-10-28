from typing import List, Optional
from pydantic import BaseModel, Field
from graphs.base import Node
from langchain_core.messages import SystemMessage, HumanMessage
from llms import GPT_4o
from models.file import File, FileType
from graphs.common.file_processing.parsing import FileParsing
import json


class CandidateExtractor(Node):
    node_name = "candidate_extractor"

    def get_model(self):
        return GPT_4o(temperature=0.2)

    def run(self, file: File):
        llm = self.get_model()

        history = [
            SystemMessage(CANDIDATE_EXTRACTOR_PROMPT),
            HumanMessage(file.content)
        ]
        
        class UnprocessedCandidate(BaseModel):
            full_name: str = Field(..., example="John Doe")
            email: Optional[str] = Field(None, example="john.doe@example.com")
            phone_number: Optional[str] = Field(None, example="+1 234 567 8900")
            linkedin_url: Optional[str] = Field(None, example="https://www.linkedin.com/in/johndoe/")
            resume_or_cv_url: Optional[str] = Field(None, example="https://drive.google.com/file/d/asdasdasd-qweqwewqe/view")
            current_position: Optional[str] = Field(None, example="Software Engineer at Google")
            experience_years: Optional[float] = Field(None, example=5.0, description="Years of experience")
            education: Optional[str] = Field(None, example="BSc in Computer Science, MIT")
            skills: List[str] = Field(default=[], example=["Python", "FastAPI", "PostgreSQL"])
            location: Optional[str] = Field(None, example="San Francisco, CA, USA")
            short_bio: Optional[str] = Field(None, example="Experienced backend engineer with expertise in FastAPI and cloud solutions in Russian.")

        class UnprocessedCandidates(BaseModel):
            candidates: List[UnprocessedCandidate]

        llm = llm.with_structured_output(UnprocessedCandidates)
        response = llm.invoke(history)

        results = []
        for candidate in response.candidates:
            pre_result = candidate.model_dump()
            pre_result["url_content"] = {}

            urls = []
            if candidate.linkedin_url:
                urls.append(candidate.linkedin_url)
            if candidate.resume_or_cv_url:
                urls.append(candidate.resume_or_cv_url)

            for url in urls:
                if not url.startswith(("http://", "https://")):
                    url = f"https://{url}"

                url_file = File(
                    agent_id=file.agent_id,
                    file_type=FileType.WEBFILE,
                    file_name=url,
                    webfile_url=url,
                )
                try:
                    self.run_node(FileParsing, url_file)
                    pre_result["url_content"][url] = url_file.content
                except Exception as e:
                    self.log(f"Error parsing {url}: {e}")

            history = [
                SystemMessage(CANDIDATE_EXTRACTOR_PROMPT),
                HumanMessage(json.dumps(pre_result))
            ]
            llm = self.get_model()
            llm = llm.with_structured_output(UnprocessedCandidate)
            result = llm.invoke(history).model_dump()
            results.append(result)

        return results

CANDIDATE_EXTRACTOR_PROMPT = """You are an expert resume parser specialized in extracting structured information from candidate documents. Your task is to analyze the input text and extract key candidate information accurately.

INPUT HANDLING:
- Process any document format (CV, resume, profile, etc.)
- Handle multiple languages (maintain original language in output)
- Process both structured and unstructured text
- Handle multiple candidates if present in the document

EXTRACTION RULES:
1. Names:
   - Extract full names, maintaining original format and case
   - Include any professional suffixes (PhD, MBA, etc.)

2. Contact Information:
   - Email addresses (maintain exact format)
   - Phone numbers (maintain original format with country codes if present)
   - LinkedIn URLs (complete URLs only)
   - Resume or CV URLs (complete URLs only)
3. Professional Information:
   - Current position (include company if mentioned)
   - Total years of experience (calculate from work history)
   - Location (most recent/current)

4. Education:
   - Highest degree with institution
   - Include major/specialization if available
   - Maintain original language of institutions

5. Skills:
   - Technical skills
   - Programming languages
   - Tools and frameworks
   - Soft skills if explicitly mentioned

6. Short Bio:
   - Summarize key professional identity
   - 4-5 sentences
   - Focus on current role and expertise

OUTPUT FORMAT:
Return a list of candidates, even if only one is found. For each candidate, provide:
{
    "full_name": "John Doe",
    "email": "johndoe@example.com",
    "phone_number": "+1 234 567 890",
    "linkedin_url": "https://www.linkedin.com/in/johndoe/",
    "current_position": "Software Engineer at Google",
    "experience_years": 5.0,
    "education": "BSc in Computer Science, MIT",
    "skills": ["Python", "FastAPI", "PostgreSQL"],
    "location": "San Francisco, CA, USA",
    "short_bio": "Experienced backend engineer with expertise in FastAPI and cloud solutions. Had a notable project using PostgreSQL and Docker.",
}

IMPORTANT GUIDELINES:
- Return null for fields where information is not found or unclear
- Maintain original language of the input
- Do not infer or guess missing information
- Keep original formatting for contact information
- Extract only explicitly stated skills
- Calculate experience years based on actual work history
- Ensure all URLs are complete and properly formatted
- Keep the original language of the input"""