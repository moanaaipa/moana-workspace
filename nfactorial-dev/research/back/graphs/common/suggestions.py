import json

from graphs.base import Node

from langchain_core.messages.utils import messages_from_dict
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langchain_openai import AzureChatOpenAI
from dotenv import load_dotenv

load_dotenv()

from pydantic import BaseModel, Field
from typing import List


class Response(BaseModel):
    questions: List[str] = Field(..., description="A list of questions")


class SuggestionsNode(Node):
    """
    Generate suggestions for the user based on the conversation
    Uses notifier to send the suggestions to the frontend
    """

    node_name = "suggestions"

    def get_model(self):
      model = AzureChatOpenAI(
          azure_deployment="gpt-4o",
          api_version="2024-08-01-preview",
      )
      return model
    
    def manage_history(self, history: list[SystemMessage| AIMessage | HumanMessage | ToolMessage]):
        new_messages = []
        last_system = None
        last_human = None
        last_ai = None

        for message in history:
            if message.type == "system":
                last_system = message
            elif message.type == "human":
                last_human = message
            elif message.type == "ai":
                last_ai = message

        if last_system:
            new_messages.append(last_system)
        if last_human:
            new_messages.append(last_human)
        if last_ai:
            new_messages.append(last_ai)

        return new_messages

    def run(self):
        history = messages_from_dict(self.workspace.chat_agent["history"])

        # history = self.manage_history(history)

        history.append(
            HumanMessage(
                "Give me at most three other interesting questions I might ask based on our converstion, especially pay attention to keywords in the last message."
                "For example: what other startups are in the same space? "
                "Give me url for linkedin of founder"
            )
        )

        llm = self.get_model()
        llm = llm.with_structured_output(Response)
        
        response: Response = llm.invoke(history)

        self.notifier.notify(
            self.workspace.id,
            json.dumps(
                {
                    "action": "add",
                    "item": "suggestions",
                    "object": response.questions,
                }
            ),
        )
