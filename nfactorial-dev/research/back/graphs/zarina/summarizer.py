from urllib.parse import unquote, urlparse
from pydantic import BaseModel, Field
from pytubefix import YouTube
import os
import pathlib

from pydub import AudioSegment
from openai import OpenAI
import requests
from core.config import config
from openai.types.audio.transcription_verbose import TranscriptionVerbose

from models import ZarinaVideo, ZarinaVideoFrame

from services.email_service import send_report_email

from core.config import config
from graphs.base import Graph, Node
from openai import OpenAI
from core.posthog_log import posthog_log as posthog
from graphs.common.file_processing.parsers import PdfParser, PPTXParser
from models.pitch_file import ReportFile
import re
from langsmith import traceable
import shutil
import random
from langchain_openai import AzureChatOpenAI, ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
import cv2
import base64
from io import BytesIO
from PIL import Image
import os

class SummarizeVideoNode(Node):

    node_name = "Summarize Video"

    @traceable(name="Getting summary")
    def get_summary(self, zarina_video: ZarinaVideo):

        transcripts = [TranscriptionVerbose.model_validate_json(transcript) for transcript in zarina_video.transcripts]

        language = transcripts[0].language
        
        summary = ""
        second = 1000
        
        
        events = []
        
        for idx in range(len(transcripts)):
            
            def to_real_time(time):
                time = int(time)
                time = time + (zarina_video.slice_size * idx - (0 if idx == 0 else zarina_video.slice_offset)) // second
                return time
                

            transcript = transcripts[idx]
            content = ""
            for segment in transcript.segments:
                
                events.append((
                    to_real_time(segment.start),
                    f"Segment: {to_real_time(segment.start)} - {to_real_time(segment.end)}: Text: {segment.text}"
                ))
        
        for frame in zarina_video.frames:
            events.append((
                frame.frame_time,
                f"Frame: {frame.frame_time}: {frame.description}"
            ))

        events = sorted(events, key=lambda x: x[0])

        limit = 10000
        
        partitions = []
        current_partition = []
        current_length = 0

        for event in events:
            _, description = event
            description_length = len(description)

            # Check if adding this event exceeds the max_len
            if current_length + description_length > limit:
                # Finalize the current partition and start a new one
                partitions.append(current_partition)
                current_partition = []
                current_length = 0

            # Add event to the current partition
            current_partition.append(event)
            current_length += description_length

        # Add the last partition if it has any events
        if current_partition:
            partitions.append(current_partition)


        summary = ""
        
        for idx, partition in enumerate(partitions):
            prompt = f"""
Task: Create a detailed and structured text based on the provided material (audio transcript and visual frame descriptions). The text should resemble a tutorial or article section, providing clear explanations and insights as if part of a larger guide or lesson. It should not include standalone introductions or conclusions but should seamlessly integrate into a larger combined tutorial later.

Requirements:

Language Consistency: Write the text in {language} language.
Content: Expand on the ideas from the transcript and visual descriptions to create a clear, informative, and engaging section. Add explanations, examples, or instructions where relevant to make the content feel like part of a comprehensive tutorial.
Independence: Avoid mentioning the original video or the process of creating this text. Focus solely on delivering the content as if it were an original tutorial or lesson.
Structure: Present the information in a logical, organized way with headings, bullet points, or numbered steps where appropriate, but avoid framing it as a standalone piece.

This is {idx + 1}/{len(partitions)} part of the tutorial and its covers {partition[0][0]} - {partition[-1][0]} seconds of the video while video length is about {partitions[-1][-1][0]} seconds.
Do not mention it in the text. It is just for your reference.

Use markdown to format the text.
                """

            content = "".join([f"{description}\n" for _, description in partition])

            llm = AzureChatOpenAI(
                azure_deployment="gpt-4o",
                api_version="2023-08-01-preview",
                temperature=0.2,
            )

            msg = llm.invoke([
                SystemMessage(prompt),
                HumanMessage(content)
            ])
            
            summary += msg.content


        return summary

    @traceable(name="Paraphrasing")
    def paraphrase(self, zarina_video: ZarinaVideo, summary: str):

        transcripts = [
            TranscriptionVerbose.model_validate_json(transcript)
            for transcript in zarina_video.transcripts
        ]

        language = transcripts[0].language

        prompt = f"""
I have drafted a set of notes that need refinement and enhancement. Your task is as follows:

1. **Clarity and Structure:** Organize the content for improved coherence, grammatical accuracy, and readability, ensuring a polished and professional tone.  
2. **Content Expansion:** Expand on key points by adding relevant details, real-world examples, or practical applications where appropriate.  
3. **Audience Alignment:** Adapt the content’s style and depth to align with [insert target audience, e.g., "technical professionals," "business executives," etc.].  
4. **Practicality:** Include actionable insights, illustrative examples, and best practices to make the content more engaging and applicable.  
5. **Core Integrity:** Preserve the original intent and meaning of the notes while enhancing their depth and clarity.  
6. **Highlighting and Formatting:** Use **Markdown** to structure the output clearly, including headers, lists, bold/italic text, and other elements to emphasize critical points.

**Output Requirements:**
- The rewritten content must be in **{language}**.
- Use **Markdown** formatting to improve readability and presentation.

Please find the original notes below for your reference:
    """

        llm = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )

        summary = llm.invoke([SystemMessage(prompt), HumanMessage(summary)]).content

        return summary


    def run(self, zarina_video: ZarinaVideo):

        summary = self.get_summary(zarina_video)
        
        summary = self.paraphrase(zarina_video, summary)
        
        zarina_video.markdown = summary
        
        self.db.commit()
