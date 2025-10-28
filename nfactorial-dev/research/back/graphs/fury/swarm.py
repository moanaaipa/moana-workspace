
from langchain_openai import AzureChatOpenAI
from sqlalchemy import select, func, and_

from models import File, Webfile

from graphs.base import Node, Graph


from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
from langchain_core.messages.base import messages_to_dict
from langchain_core.messages.utils import messages_from_dict

from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv

from dateutil.relativedelta import relativedelta

from models.agent import Agent
from models.user import User
from models.workspace import Workspace
from sqlalchemy.orm import joinedload
from models.usage import Usage
from services.email_service import send_completion_email

from langchain_community.chat_models import ChatDeepInfra
from datetime import datetime


load_dotenv()


class LlamaSwarmQueryNode(Graph):
    
    def get_model(self):
        model = ChatDeepInfra(
            model="meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo", 
            temperature=0.2, 
            # max_tokens=100,
        )
        return model
  
    def run(self, file_id, query):
        llm = self.get_model()
        result = llm.invoke(messages_from_dict(query))

        try:
            lines = result.content.split('\n')
            include_line = lines[0].split(": ")
            analysis_line = lines[1].split(": ")
            include = include_line[1].strip()
            analysis = analysis_line[1].strip()
            return { "file_id": file_id, "include": include, "analysis": analysis }
        except Exception as e:
            print(e)
            return None


class GptSwarmQueryNode(Graph):
    
    def get_model(self):
        from llms import GPT_4o    
        model = GPT_4o(
            temperature=0.2,
        )
        return model
  
    def run(self, file_id, query):
        llm = self.get_model()
        llm = llm.with_structured_output({
            'name': 'response',
            'description': 'A structured response containing file details and analysis.',
            'parameters': {
                'type': 'object',
                'properties': {
                    'include': {
                        'description': 'yes or no',
                        'type': 'string'
                    },
                    'analysis': {
                        'description': 'relevant content',
                        'type': 'string'
                    }
                },
                'required': ['include', 'analysis']
            }
        })

        result = llm.invoke(messages_from_dict(query))
        if result is None:
            return None
        return { "file_id": file_id, "include": result["include"], "analysis": result["analysis"] }
    

class SwarmNode(Node):
    
    def get_model(self):
      model = AzureChatOpenAI(
          azure_deployment="gpt-4o-mini",
          api_version="2023-08-01-preview",
          temperature=0.2,
      )
      return model

    node_name = "swarm"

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
        system_prompt = """
You are paraphrasing agent. You will be given User Query.Your task is to change the initial query to more reasoned and clear query.
The final version of the query will be directed and executed by research agent to find the relevant information based on query on research paper, books and etc.
Sometimes it's better to decipher the acronym or abbreviation for the agent.
You must output just the final version of the query. Nothing else!
It is important that your changes are minimal and affect only where it is needed
It is crucial for query to be very clear as other agents' responses depend on your query.
"""
        response = llm.invoke([SystemMessage(system_prompt),HumanMessage(query)])
        return response['reasoned_query']

    def run(self, query: str, reply):
        
        original_query = query

        agent_id = self.workspace.agent_id
        
        # workspace owner's email
        user = self.db.execute(
            select(User)
            .join(Workspace, Workspace.owner_id == User.id)
            .where(Workspace.id == self.workspace.id)
        ).scalars().first()

        usage = self.db.execute(
            select(Usage)
            .where(
                and_(
                    Usage.user_id == user.id,
                    func.json_extract_path_text(Usage.details, 'agent_type') == 'q/a'
                )
            )
        ).scalars().first()

        if not usage or not usage.details:
            raise ValueError("No usage details found for the user.")

        query_node_type = usage.details.get("model", "llama")  # Default to 'llama'

        if user.email in ['suleimenov@gmail.com', 'nurda.bolatov@gmail.com', 'albkfil@gmail.com']:
            query_node_type = 'gpt'
        
        files = self.db.query(File).filter(File.agent_id == agent_id).all()

        all_files = files
        all_files_dict = {}
        for file in files:
            all_files_dict[file.id] = file

        # len() gives the number of characters and, on average, 4 characters are equal to 1 token
        # so we use len() as an efficient proxy for number of tokens
        # by sending chunks of 450000 chars ~ 112500 tokens, we are only focusing on not hitting the 128K token limit
        # and trying to minimize the number of agents being used, however TPM might be a problem
        # and response quality might be better with smaller chunks.
        queries = []
        for resource in all_files:
            content = resource.content
            if not content:
                content = ""

            if len(content) == 0:
                continue
            
            
            # while it is too big for halving, we trim off 450k chars from the start of the file ~ 112500 tokens
            # now using 200k chars ~ 50000 tokens
            chunk_size = 200000

            while len(content) > 2 * chunk_size:
                chunk = content[:chunk_size]
                content = content[chunk_size:]
                queries.append((
                    resource.id,
                    [
                        SystemMessage(system_prompt.format(file_data=chunk)),
                        HumanMessage(query),
                    ]
                ))

            if len(content) > chunk_size:
                # the remaining content will be sent in two halves.
                half_length = len(content) // 2
                queries.append((
                    resource.id,
                    [
                        SystemMessage(system_prompt.format(file_data=content[:half_length])),
                        HumanMessage(query),
                    ]
                ))
                queries.append((
                    resource.id,
                    [
                        SystemMessage(system_prompt.format(file_data=content[half_length:])),
                        HumanMessage(query),
                    ]
                ))
            else:
                queries.append((
                    resource.id,
                    [
                        SystemMessage(system_prompt.format(file_data=content)),
                        HumanMessage(query),
                    ]
                ))
        
        number_of_workers = 10
        eta = (len(queries) * 2) // number_of_workers  # Estimated time in seconds
        intervals = ['days', 'hours', 'minutes', 'seconds']
        eta_ai = relativedelta(seconds=eta)
        eta_ai_str = ' '.join('{} {}'.format(getattr(eta_ai, k), k) for k in intervals if getattr(eta_ai, k))
        eta_human = relativedelta(seconds=eta * 60)
        eta_human_str = ' '.join('{} {}'.format(getattr(eta_human, k), k) for k in intervals if getattr(eta_human, k))

        if eta >= 300:
            reply(f"Your request will be ready in approximately {eta_ai_str}. We'll send the results to your email at {user.email} when it's ready. Feel free to take a break or grab a cup of coffee.")
        elif eta > 30:
            reply(f"Your request will be ready in approximately {eta_ai_str}. A human would take {eta_human_str} of focused work without any breaks.")


        def build_chain(queries):
            from celery import chain
            from tasks.agent_tasks import swarm_query_task
            if not queries:
                return None
            else:
                # Initialize the chain with the first query and an empty results list
                first_task = swarm_query_task.s([], queries[0][0], queries[0][1], query_node_type)
                tasks = [first_task]
                # Add the rest of the tasks to the chain
                for file_id, query in queries[1:]:
                    tasks.append(swarm_query_task.s(file_id, query, query_node_type))
                return chain(*tasks)
        
        queries = [(file_id, messages_to_dict(query)) for file_id, query in queries]


        answers = []
        
        chunk_size = len(queries) // number_of_workers
        query_chunks = [queries[i:i + chunk_size] for i in range(0, len(queries), chunk_size)]

        results = []
        for query_chunk in query_chunks:
            chain = build_chain(query_chunk)
            if chain:
                results.append(chain.apply_async())

        # TODO while waiting for the results, we can process another chunk

        for result in results:
            answers += result.get(disable_sync_subtasks=False)

        responses = []
        used_files = {}
        for answer in answers:
            if answer is None or answer["include"] != "yes" or answer["analysis"] == "":
                continue
            analysis = answer["analysis"]
            file: File = all_files_dict[answer["file_id"]]
            source = file.webfile_url if file.webfile_url is not None else file.file_name

            if answer["file_id"] in used_files:
                responses[used_files[answer["file_id"]]]["analysis"] += " " + analysis
            else:
                used_files[answer["file_id"]] = len(responses)
                responses.append({
                    "analysis": analysis,
                    "source": source
                })

        response = ""
        for idx, r in enumerate(responses):        
            analysis = r["analysis"]
            source = r["source"]
            response += f"{idx + 1}. {analysis} Source: {source}\n\n"

        response = response.strip()
        
        if response == "":
            response = "Couldn't find any relevant data matching your request."
        if eta >= 300:
            send_completion_email(
                user.email, 
                self.workspace.agent.name, 
                agent_id, 
                self.workspace.id, 
                original_query, 
                response, 
                eta_ai_str, 
                eta_human_str
            )

        return response


system_prompt = """
You’re a world-class Data Assistant analyzing, assessing, and summarizing information from various files.

Objective: Use the provided file to deliver a precise and detailed response to the user's query.

Avoid including information that has already been summarized or overlaps with previous responses.

Before answering, think step-by-step, but don’t show your thinking process. Only provide the final analysis. Outstanding responses will be rewarded.

<file>
{file_data}
</file>

Format your response as follows:

include: "yes" if the contents of the file match the user query; "no" otherwise. do not include quotes.
analysis: relevant content.
"""
