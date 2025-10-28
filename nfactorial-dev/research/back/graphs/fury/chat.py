from datetime import datetime

from sqlalchemy import and_, select, func, update
from models import Message, Agent, User, Usage, Workspace, File

from graphs.base import Node

from langchain_core.messages.base import messages_to_dict
from langchain_core.messages.utils import messages_from_dict
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langchain_openai import AzureChatOpenAI

from langchain_core.tools import tool

from .file_search import FileSearchNode
from .code_generation import CodeGenerationNode
from .swarm import SwarmNode
from core.posthog_log import posthog_log as posthog

class ChatNode(Node):

    node_name = "chat"

    def get_reasoned_query(self, query: str):
        llm = self.get_model()
        llm = llm = llm.with_structured_output({
            'name': 'response',
            'description': 'A structured reasoned query.',
            'parameters': {
                'type': 'object',
                'properties': {
                    'reasoned_query': {
                        'description': 'Reasoned query.',
                        'type': 'string'
                    }
                },
                'required': ['reasoned_query']
            }
        })
        agent: Agent = self.workspace.agent
        system_prompt = f"""
You are a Paraphrasing Agent. 
Your task is to refine the User Query into a clearer, more reasoned version before it is processed by a tool involving multiple specialized agents. 
Each agent handles specific content, such as documents, research papers, or datasets. 
Your goal is to rephrase the query while maintaining the original intent and avoiding unnecessary changes.

Guidelines:
Minimal and Necessary Edits:
    Make only minimal changes to enhance clarity without altering the original meaning.
    Do not add new information, assumptions, or context that was not provided by the user.
Clarify Ambiguous Queries:
    If the user's query is too vague or lacks necessary specifics, rephrase it for clarity without adding new elements.
    Example:
        Original: "Leadership candidates"
        Paraphrased: "Do you have information on candidates for leadership roles?"
Avoid Adding Assumptions:
    Do not introduce additional qualifications, skills, trends, or interpretations unless explicitly mentioned by the user.
    Example:
        Original: "CTO candidates"
        Incorrect Paraphrase: "Can you provide insights on CTO candidates focusing on leadership and technical skills?"
        Correct Paraphrase: "Do you have information on candidates for the Chief Technology Officer (CTO) role?"
Rephrasing Total Number Questions:
    If the query asks for a total number (e.g., "How many projects are completed?"), rephrase it as an open-ended question to allow agents to provide any relevant information they have, even if they cannot provide a total count.
    Example:
        Original: "How many alumni became serial founders?"
        Paraphrased: "Do you have information on alumni who became serial founders?"
Decipher Acronyms and Abbreviations:
    Expand any acronyms or abbreviations for clarity, as some agents may not recognize them.
        Example:
        Original: "YC startups"
        Paraphrased: "Y Combinator startups"
Maintain Original Intent and Scope:
    Ensure the rephrased query closely matches the user's original request without altering its focus or broadening/narrowing its scope.
    Preserve the core question or request as specified by the user.
Generalize Instructions:
    Apply these guidelines broadly and consistently across all queries.
    Do not hardcode specific examples; ensure that the approach works for a variety of queries without focusing on specific scenarios.

Output Requirement:
    Provide only the final rephrased version of the query.
    Do not include any additional explanations, comments, or metadata.


Below is the prompt of the agent that will execute tool:
{agent.system_prompt}

Below is the user query:  
{query}
"""
        response = llm.invoke([SystemMessage(system_prompt)])
        return response['reasoned_query']

    def get_model(self):
      model = AzureChatOpenAI(
          azure_deployment="gpt-4o",
          api_version="2023-08-01-preview",
          temperature=0.2,
      )
      return model
    
    def manage_history(self, history: list[SystemMessage| AIMessage | HumanMessage | ToolMessage], original_history_length: int):
        new_messages = []
        tool_call_ids_to_remove = set()
        for idx, message in enumerate(history):
            if idx < original_history_length and message.type == "ai" and message.tool_calls:
                tool_call_ids_to_remove = set([tool_call["id"] for tool_call in message.tool_calls])
            elif message.type != "tool" or message.tool_call_id not in tool_call_ids_to_remove:
                new_messages.append(message)
            elif message.type == "tool" and message.tool_call_id in tool_call_ids_to_remove:
                tool_call_ids_to_remove.remove(message.tool_call_id)
        return new_messages

    def run_swarm_deep_search(self,query):
        print(f'Running Deep Search with query: {query}')
        posthog.capture(self.workspace.id, 'Running Deep Search', {
            'query': query
        })
        query_format = self.get_reasoned_query(query)
        return self.run_node(SwarmNode, query_format, self.reply)
    
    def update_usage(self, is_deep_search: bool):
        try:
            # Use sync query
            
            usage = self.db.execute(
                select(Usage)
                .where(
                    and_(
                        Usage.user_id == self.workspace.owner_id,
                        Usage.is_active == True,
                        func.json_extract_path_text(Usage.details, 'agent_type') == 'q/a'
                    )
                )
            ).scalars().first()

            if not usage:
                print(f"Usage record not found for user_id: {self.workspace.owner_id}")
                return

            print(usage)
            
            # Create new details dictionary with updated counts
            new_details = dict(usage.details)
            if is_deep_search:
                deep_used = new_details.get("deep_search_used", 0)
                new_details["deep_search_used"] = deep_used + 1
            else:
                shallow_used = new_details.get("shallow_search_used", 0)
                new_details["shallow_search_used"] = shallow_used + 1

            # Update the database
            self.db.execute(
                update(Usage)
                .where(Usage.id == usage.id)
                .values(details=new_details)
            )
            self.db.commit()

        except Exception as e:
            print(f"Error updating usage: {e}")
            self.db.rollback()

    def run(self, message: str, is_deep_search: bool):
        
        posthog.capture(self.workspace.id, 'ChatNode Run Started', {
            'message': message,
            'deep_search': is_deep_search
        })

        history = messages_from_dict(self.workspace.chat_agent["history"])
        agent: Agent = self.workspace.agent
        prompt = agent.system_prompt + """
You have available tools to help you with your search.
1. Query. Use this tool to search through all the available data user has provided. 
For example, browse through the books, files, pdfs, etc to find the information you need.
This tool has a parameter of query representing the user prompt.YOU HAVE TO GIVE INITIAL USER QUERY
IT IS IMPORTANT TO NOT CHANGE IT AND DIRECTLY GIVE TO THE TOOL.
If user query is 'What are best candidates for CTO position in my company', you have to give as parameter in the tool 'What are best candidates for CTO position in my company'.
You should use this tool almost every message. Unless you are sure that user's request is extremely basic then you can reply without executing tool.
However mostly you should use tool all the time
"""

        if len(history) == 0:
            history.append(SystemMessage(prompt))
        else:
            history[0] = SystemMessage(prompt)

        history.append(HumanMessage(message))

        newMessage = Message(
            workspace_id=self.workspace.id,
            created_at=datetime.now(),
            author="You",  # or "User"
            content=message,
        )

        self.db.add(newMessage)
        self.db.commit()
        
        posthog.capture(self.workspace.id, 'User Message Added', {
            'content': message
        })


        @tool
        def query(query: str) -> str:
            """
            File search tool that searches through all the available data user provided.
            """
            if is_deep_search:
                total_files_count = (
                    self.db.execute(
                        select(func.count(File.id)).filter_by(agent_id=self.agent.id)
                    )
                    .scalars()
                    .one()
                )

                total_parsed_files_count = (
                    self.db.execute(
                        select(func.count(File.id))
                        .filter_by(agent_id=self.agent.id)
                        .where(File.jsonb.isnot(None))
                    ).scalar()
                )
                if self.agent.user.is_premium:
                    try:
                        if total_parsed_files_count == total_files_count:
                            query_response = self.run_node(CodeGenerationNode, query)
                            if query_response is None or query_response == "" or query_response == []:
                                return self.run_swarm_deep_search(query)                        
                            return query_response
                        else:
                            return self.run_swarm_deep_search(query)
                    except Exception as e:
                        return self.run_swarm_deep_search(query)
                else:
                    return self.run_swarm_deep_search(query)
            else:
                print(f'Running RAG query with query: {query}')
                posthog.capture(self.workspace.id, 'Running RAG Query', {
                    'query': query
                })
                agent: Agent = self.workspace.agent
                return self.run_node(FileSearchNode, query, assistant_id=agent.assistant_id, vector_store_id=agent.vector_store_id)
        

        tools = [
            query,
        ]

        llm = self.get_model()
        llm = llm.bind_tools(tools)
        did_use_tools = False
        original_history_length = len(history)

        for _ in range(20):

            ai_msg: AIMessage = llm.invoke(self.manage_history(history, original_history_length))
            history.append(ai_msg)

            if not ai_msg.tool_calls:
                self.workspace.chat_agent["history"] = messages_to_dict(history)

                ai_reply = ""
                if did_use_tools:
                    ai_reply = "*Note: This answer might be incomplete.*\n\n"
                    if is_deep_search:
                        ai_reply = "*Note: This answer is more complete, but might not be 100% accurate.*\n\n"

                ai_reply += ai_msg.content
                self.reply(ai_reply)
                posthog.capture(self.workspace.id, 'AI Response Generated', {
                    'response': ai_msg.content,
                    'did_use_tools': did_use_tools,
                    'deep_search': is_deep_search
                })
                
                if did_use_tools:
                    self.update_usage(is_deep_search)
                
                break

            for tool_call in ai_msg.tool_calls:
                did_use_tools = True
                selected_tool = None
                for cond_tool in tools:
                    if cond_tool.name == tool_call["name"].lower():
                        selected_tool = cond_tool
                        break
                if not selected_tool:
                    raise ValueError(f"Tool {tool_call['name']} not found")
                tool_msg = selected_tool.invoke(tool_call)
                history.append(tool_msg)
                posthog.capture(self.workspace.id, 'Tool Used', {
                    'tool_name': selected_tool.name,
                    'tool_call': tool_call
                })
