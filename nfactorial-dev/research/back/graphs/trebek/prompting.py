from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from graphs.base import Node
from models import Agent
from core.posthog_log import posthog_log as posthog
from graphs.common.file_processing.summary import SummaryNode


class PromptingNode(Node):
    node_name = "prompting"

    def get_model(self, model_name: str = "gpt-4o-mini"):
        return AzureChatOpenAI(
            azure_deployment=model_name,
            api_version="2023-08-01-preview",
            temperature=0.2,
        )

    def split_list(self, lst):
        """
        A recursive function that replaces every element in the list with its two halves if len(element)>120000.
        """
        new_list = []
        for element in lst:
            if len(element) > 120000:
                mid = len(element) // 2
                new_list.extend(self.split_list([element[:mid], element[mid:]]))
            else:
                new_list.append(element)
        return new_list

    def summarize(self, file_content: str):
        """
        Summarizes the provided text chunk into a concise summary.

        Args:
            file_content (str): The text content to summarize.

        Returns:
            str: The summary of the text chunk.
        """
        llm = self.get_model()

        prompts = [
            [
                SystemMessage(
                    "You’re a world-class assistant summarizing content for analysis. "
                    "Provide a concise summary of the provided text."
                ),
                HumanMessage(file_content),
            ]
        ]

        summaries = llm.batch(prompts)
        summary = "\n".join([summary.content for summary in summaries])

        posthog.capture(
            "prompting_node",
            "File Summarized",
            {
                "content_length": len(file_content),
                "summary_length": len(summary),
            },
        )

        return summary

    def generate_name_and_description(self, user_prompt: str, all_files_content: list) -> tuple[str, str]:
        """
        Generates the quiz's name and description based on the user prompt and file summaries.

        Args:
            user_prompt (str): The user's input about the quiz purpose.
            all_files_content (list): Summarized contents of related files.

        Returns:
            tuple[str, str]: The name and description for the quiz.
        """
        class Response(BaseModel):
            name: str = Field(..., description="Name for the quiz")
            description: str = Field(..., description="Description for the quiz")

        llm = self.get_model()
        llm = llm.with_structured_output(Response)

        # Construct the user message
        user_message = user_prompt + "\nHere are summaries of related files to help you:"
        for i, content in enumerate(all_files_content):
            user_message += f"\nFile #{i + 1} Summary: {content}"

        response: Response = llm.invoke(
            [
                SystemMessage(
                    "You are tasked with creating a name and description for a quiz. "
                    "Use the user's input and provided summaries to generate the name and description."
                ),
                HumanMessage(user_message),
            ]
        )

        posthog.capture(
            "prompting_node",
            "Quiz Name and Description Generated",
            {"name": response.name, "description": response.description},
        )

        return response.name, response.description

    def run(self, agent_id: str):
        """
        Generates a name and description for the quiz based on the agent's data and file summaries.

        Args:
            agent_id (str): The ID of the agent associated with the quiz.
        """
        agent = self.db.query(Agent).filter(Agent.id == agent_id).first()

        if not agent:
            raise ValueError("Agent not found")

        posthog.capture(
            "prompting_node",
            "Run Started",
            {"agent_id": agent_id, "status": "Generating Name and Description"},
        )

        # Summarize the agent's related files
        all_files_content = self.run_node(SummaryNode, agent, 10)
        all_files_content = self.split_list(all_files_content)

        # Generate name and description
        name, description = self.generate_name_and_description(agent.prompt, all_files_content)

        # Update the agent with the generated name and description
        agent.name = name
        agent.description = description
        self.db.commit()

        posthog.capture(
            "prompting_node",
            "Run Completed",
            {"agent_id": agent_id, "name": name, "description": description},
        )

        self.log(f"Prompting completed for agent {agent_id}")
