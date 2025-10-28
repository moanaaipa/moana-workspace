from models import User, YoutubeVideo
from models.mctube import YouTubeVideoStatus
from core.config import config
from graphs.base import Graph, Node
import re

from openai.types.audio.transcription_verbose import TranscriptionVerbose

from .models import Nugget
from langchain_openai import AzureChatOpenAI, ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from pydantic import BaseModel, Field
import math

class CookNuggetsNode(Node):

    node_name = "cooking nuggets"

    
    
    def get_nuggets(self, text: str):
        
        prompt = """
You are an assistant that identifies and extracts the most insightful 'nuggets' from a given transcript. A 'nugget' is a moment of genuine insight, such as:

A statement that can stand on its own and is immediately meaningful, even to someone who hasn’t heard the whole podcast.
A surprising or counterintuitive perspective that goes beyond common knowledge or well-trodden ideas.
A novel connection or analogy that sheds new light on a familiar topic.
An observation that feels fresh, unique, or thought-provoking enough to potentially alter the listener’s understanding of the subject.
Your Task:

Read the provided transcript carefully.
Identify the top 20 most insightful nuggets.
These should not be obvious, trivial statements or widely known facts.
Focus on insights that feel original and could inspire a 'wow' reaction.
For each nugget:
Provide a polished excerpt from the transcript (up to 20 sentences, more only if absolutely necessary for clarity).
Ensure each excerpt can stand on its own without the full context of the transcript.
Explain briefly why it’s insightful: What makes it unique, surprising, or transformative?
How to Polish Excerpts:

Remove all filler words and non-verbal utterances: "um", "ah", "you know", etc.
Remove partial or unfinished sentences, repeated words, or stammering.
Preserve the original meaning and tone of the speaker as much as possible.
Smooth out sentence structures and correct minor grammatical errors.
Use ellipses (...) to indicate any omitted sections without losing essential meaning.
Do not add new words that change the original intent; only clarify for readability.
Output format: Nugget 1:
Why it’s insightful: …
Excerpt: "…"
Nugget 2:
Why it’s insightful: …
Excerpt: "…"
... (continue until 20 nuggets are listed)

Remember: Each nugget should be unique, thought-provoking, and highlight a perspective or idea that isn’t commonly discussed. The 'Why it’s insightful' section should help the reader understand the practical, intellectual, or conceptual value of the excerpt.
Note: Nuggets must be in the same language as the transcript.
"""

        llm = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )
        llm_backup = ChatOpenAI(
            model="gpt-4o",
            temperature=0.2,
        )

        class Response(BaseModel):
            nuggets: list[Nugget] = Field(..., title="Nuggets")

        try:
            response: Response = llm.with_structured_output(Response).invoke(
                [
                    SystemMessage(prompt),
                    HumanMessage(text),
                ]
            )
        except Exception as e:
            response: Response = llm_backup.with_structured_output(Response).invoke(
                [
                    SystemMessage(prompt),
                    HumanMessage(text),
                ]
            )

        return response.nuggets

    def get_best_nuggets(self, text: str, duration: int | None):
        
        
        nuggets: list[Nugget] = []
        
        for i in range(0, len(text), 100000):
            nuggets += self.get_nuggets(text[i:i+100000])
        
        
        if duration:
            nuggets_count = max(math.ceil(duration // 150), 10)
        else:
            nuggets_count = 10
        prompt = f"""
You are an assistant tasked with selecting the top {nuggets_count} “nuggets” from a given collection of candidate nuggets.
These nuggets are short excerpts intended to stand alone as insightful or surprising moments.

Selection Criteria:

Insightfulness & Originality: How surprising, fresh, or uniquely valuable is the idea? Does it offer a novel perspective or reframe a common issue in an unexpected way?
Clarity & Self-Containment: Can the nugget be fully understood on its own, without additional context?
Relevance & Timeliness: Does it address topics or ideas of current significance, cultural relevance, or broad human interest?
Emotional Resonance: Does it inspire curiosity, awe, inspiration, or another strong emotional reaction?
Instructions:

Review all provided nuggets thoroughly.
Select the {nuggets_count} that best meet the criteria above (no need to rank or order them).
For each chosen nugget, include the exact text as provided (no alterations) and provide a concise explanation of why you selected it, explicitly referencing the criteria that apply.
Output Format:

Nugget 1:

Why chosen (refer to criteria): …
Excerpt: "…"
Nugget 2:

Why chosen: …
Excerpt: "…"
… and so forth until you have listed all {nuggets_count} chosen nuggets.

Use the criteria above as guiding principles for your selections.
"""
        llm = AzureChatOpenAI(
            azure_deployment="o1-preview",
            api_version="2023-08-01-preview",
            temperature=1,
        )
        llm_backup = ChatOpenAI(
            model="o1-preview",
            temperature=1,
        )
        nuggets_str = "".join(
            [f"{nugget.reason}\n{nugget.excerpt}\n\n\n" for nugget in nuggets]
        )
        try:
            ai_msg = llm.invoke(
                [
                    HumanMessage(prompt),
                    HumanMessage(nuggets_str),
                ]
            )
        except Exception as e:
            ai_msg = llm_backup.invoke(
                [
                    HumanMessage(prompt),
                    HumanMessage(nuggets_str),
                ]
            )

        class Response(BaseModel):
            nuggets: list[Nugget] = Field(..., title="Nuggets")

        llm = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )
        llm_backup = ChatOpenAI(
            model="gpt-4o",
            temperature=0.2,
        )
        try:
            response: Response = llm.with_structured_output(Response).invoke(
                f"Parse the nuggets:\n {ai_msg.content}"
            )
        except Exception as e:
            response: Response = llm_backup.with_structured_output(Response).invoke(
                f"Parse the nuggets:\n {ai_msg.content}"
            )

        return response.nuggets


    def run(self, youtube_video: YoutubeVideo):
        
        youtube_video.status = YouTubeVideoStatus.NUGGETSING
        self.db.commit()
        
        transcripts = [TranscriptionVerbose.model_validate_json(transcript) for transcript in youtube_video.transcripts]
        
        full_transcript = "\n".join([transcript.text for transcript in transcripts])
        
        nuggets = self.get_best_nuggets(full_transcript, youtube_video.duration)
        
        return nuggets