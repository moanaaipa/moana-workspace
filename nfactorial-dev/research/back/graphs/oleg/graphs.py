from datetime import datetime

from graphs.base import Graph, WorkspaceGraph
from models import Integration
from .chat import ChatNode
from .workspace import SetupNode
from .insighter import Insighter
from graphs.base import AgentGraph
from .data_retrievers import IntegrationDataRetriever, StructuredDataRetriever, SQLDataRetriever



def get_table_info(agent):
    data_retriever: IntegrationDataRetriever = None
    if not agent.integrations:
        data_retriever = StructuredDataRetriever(agent)
    else:
        integration = agent.integrations[0]
        data_retriever = SQLDataRetriever(integration)
    
    tables_info = data_retriever.get_info()
    return tables_info


class MessageGraph(WorkspaceGraph):

    graph_version = "Oleg recieves a message"

    
    def run(self, message: str):
        try:
            if self.agent.integrations:
                integration = self.agent.integrations[0]
                if not integration.table_schema:
                    print(1)
                    schema = get_table_info(self.agent)
                    integration.table_schema = schema
                    self.db.commit()
                else:
                    print(2)
                    schema = integration.table_schema
            else:
                print(3)
                schema = get_table_info(self.agent)

            self.context["table_schema"] = schema
            self.log(f"Table schema: {self.context['table_schema']}")
            self.context["db_queries"] = []
            self.context["query_history"] = {}
            self.run_node(
                ChatNode, 
                message=message,
            )
        except Exception as e:
            self.reply("An error occurred while processing the message. Please try again later.")
            raise e

class InsightGraph(AgentGraph):

    graph_version = "InsightGraph"

    def run(self):
        if self.agent.integrations:
            integration = self.agent.integrations[0]
            if not integration.table_schema:
                schema = get_table_info(self.agent)
                integration.table_schema = schema
                self.db.commit()
            else:
                schema = integration.table_schema
        else:
            schema = get_table_info(self.agent)

        self.context["table_schema"] = schema
        self.log(f"Table schema: {self.context['table_schema']}")
        self.context["db_queries"] = []
        self.context["query_history"] = {}
        self.run_node(Insighter)

class DailySchemaGraph(AgentGraph):

    graph_version = "DailySchemaGraph"

    def run(self):
        self.log(f"I have started generating Daily Table Schemas")
        integrations = self.db.query(Integration).all()
        for integration in integrations:
            if integration.name == "google_drive" or integration.name == "amo":
                continue
            agent = integration.agent
            integration.table_schema = get_table_info(agent)
            integration.schema_updated_at = datetime.now()
            self.log(f"Generating Daily Table Schemas for {integration.name}|{agent.name}\nSchema is {integration.table_schema}")
            self.db.commit()
        self.log(f"I have finished generating Daily Table Schemas")

class SetupGraph(Graph):

    graph_version = "Oleg wakes up"

    def run(self, agent_id, workspace_id, user_id):
        self.run_node(SetupNode, agent_id, workspace_id, user_id)

