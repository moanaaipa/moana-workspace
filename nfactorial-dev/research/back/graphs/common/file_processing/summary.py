from io import BytesIO

from langchain_openai import AzureChatOpenAI
import requests
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from sqlalchemy import select
from core.config import config
from graphs.base import Node
from models import Agent, File, FileType
from models.agent import Status
from openai import OpenAI
from core.posthog_log import posthog_log as posthog
import tiktoken


class SummaryNode(Node):
    """
    Generate summary from the agent's files content
    Saved inside the file.content_summary
    Each summary is at most 100k tokens
    """

    node_name = "Generating summaries"

    def get_model(self, model_name: str = "gpt-4o-mini"):
        if model_name == "gpt-4o-mini":
            return AzureChatOpenAI(
                azure_deployment="gpt-4o-mini",
                api_version="2023-08-01-preview",
                temperature=0.2,
            )
        if model_name == "gpt-4o":
            return AzureChatOpenAI(
                azure_deployment="gpt-4o",
                api_version="2023-08-01-preview",
                temperature=0.2,
            )
        raise ValueError("Invalid model name")

    def generate_summary(self, content: str):

        # getting first 100k tokens

        encoding = tiktoken.get_encoding("cl100k_base")

        def get_number_of_tokens(text):
            return len(encoding.encode(text))

        # binary search lol
        max_tokkens = 1000000

        if get_number_of_tokens(content) > max_tokkens:
            bs_left = 0
            bs_right = len(content)

            while bs_left < bs_right:
                bs_mid = (bs_left + bs_right) // 2
                if get_number_of_tokens(content[:bs_mid]) > max_tokkens:
                    bs_right = bs_mid
                else:
                    bs_left = bs_mid + 1

            content = content[:bs_left]

        llm = self.get_model()

        response = llm.invoke(
            [
                SystemMessage(summarizer_system_prompt),
                HumanMessage(content),
            ]
        )

        return response.content


    def run(self, agent: Agent, summary_count: int):
        # where content_summary is not null
        files_with_summary = (
            self.db.query(File)
            .filter(File.agent_id == agent.id, File.content_summary.isnot(None))
            .all()
        )

        files_with_summary = files_with_summary[:summary_count]

        need_summary_count = summary_count - len(files_with_summary)

        if need_summary_count > 0:
            files_without_summary = (
                self.db.query(File)
                .filter(File.agent_id == agent.id, File.content_summary.is_(None))
                .limit(need_summary_count)
                .all()
            )

            for file in files_without_summary:
                file.content_summary = self.generate_summary(file.content)
                self.db.commit()
                files_with_summary.append(file)

        return [file.content_summary for file in files_with_summary]


summarizer_system_prompt = """
You’re a world-class Data Assistant & Researcher analyzing, assessing, and summarizing information from various files.

Objective: Use the provided file to deliver a precise and detailed summary of the file to the user's query.
Focus on the most relevant parts, but convey what the entire text is about.

Hence, provide at most 500-word summary, but if file is extremely small you can make the summary smaller: A concise summary of the file content."""
