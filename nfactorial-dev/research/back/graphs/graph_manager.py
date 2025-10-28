from sqlalchemy import select

from database.session import SessionLocal
from models import Workspace
from graphs import fury
from models.agent import AgentType

def chat_message(workspace_id: str, message: str, is_deep_search):
    fury.ChatMessageGraph.invoke(
        workspace_id=workspace_id, 
        message=message, 
        is_deep_search=is_deep_search
    )
    
    
def chat_message_arthur(workspace_id: str, message: str):
    from graphs.arthur.chat import ChatNode
    
    ChatNode.invoke(
        workspace_id=workspace_id, 
        message=message, 
    )


def chat_message_nurlan(workspace_id: str, message: str):
    from graphs.nurlan.graphs import MessageGraph
    
    MessageGraph.invoke(
        workspace_id=workspace_id, 
        message=message, 
    )
    

def chat_message_oleg(workspace_id: str, message: str):
    from graphs.oleg.graphs import MessageGraph
    
    MessageGraph.invoke(
        workspace_id=workspace_id, 
        message=message, 
    )


def chat_message_elvira(workspace_id: str, message: str):
    from graphs.elvira.graphs import MessageGraph

    MessageGraph.invoke(
        workspace_id=workspace_id,
        message=message,
    )


def create_workspace(agent_id: str, workspace_id: str, user_id: str):
    fury.SetupGraph.invoke(agent_id, workspace_id, user_id)
    

def create_agent(user_id: str, agent_type: str, language: str):
    
    if agent_type == AgentType.FURY:
        from graphs.fury.init_agent import AgentInitGraph
        agent_id = AgentInitGraph.invoke(user_id, language)
        return agent_id
    
    if agent_type == AgentType.ARTHUR:
        from graphs.arthur.init_agent import InitAgentNode
        agent_id = InitAgentNode.invoke(user_id, language)
        return agent_id
    
    if agent_type == AgentType.TREBEK:
        from graphs.trebek.init_agent import InitAgentNode
        agent_id = InitAgentNode.invoke(user_id, language)
        return agent_id
    
    if agent_type == AgentType.NURLAN:
        from graphs.nurlan.init_agent import AgentInitGraph
        agent_id = AgentInitGraph.invoke(user_id, language)
        return agent_id

    if agent_type == AgentType.OLEG:
        from graphs.oleg.init_agent import AgentInitGraph
        agent_id = AgentInitGraph.invoke(user_id, language)
        return agent_id

    if agent_type == AgentType.ELVIRA:
        from graphs.elvira.init_agent import AgentInitGraph
        agent_id = AgentInitGraph.invoke(user_id, language)
        return agent_id
    
    if agent_type == AgentType.RECRUITER:
        from graphs.recruiter.init_agent import AgentInitGraph
        agent_id = AgentInitGraph.invoke(user_id, language)
        return agent_id

    raise ValueError(f"Unknown agent type: {agent_type}")


def split_file(agent_id: str, agent_type: str, file_id: str):
    if agent_type == AgentType.FURY:
        return

    if agent_type == AgentType.ARTHUR:
        from graphs.arthur.split_file import SplitFile

        SplitFile.invoke(
            agent_id=agent_id,
            file_id=file_id,
        )
        return
    
    if agent_type == AgentType.TREBEK:
        return

    raise ValueError(f"Unknown agent type: {agent_type}")

def validate_file(agent_id: str, agent_type: str, file_id: str):
    result = None

    if agent_type == AgentType.ELVIRA:
        from graphs.elvira.file_validatator import FileValidator
        result = FileValidator.invoke(
            agent_id=agent_id,
            file_id=file_id,
        )
    
    if agent_type == AgentType.OLEG:
        from graphs.oleg.file_validator import FileValidator
        result = FileValidator.invoke(
            agent_id=agent_id,
            file_id=file_id,
        )
    
    return result

def process_file(agent_id: str, agent_type: str, file_id: str):

    if agent_type == AgentType.FURY:
        from graphs.fury.file_process import FileProcess

        FileProcess.invoke(
            agent_id=agent_id,
            file_id=file_id,
        )
        return

    if agent_type == AgentType.ARTHUR:
        from graphs.arthur.file_process import FileProcess

        FileProcess.invoke(
            agent_id=agent_id,
            file_id=file_id,
        )
        return
    
    if agent_type == AgentType.TREBEK:
        from graphs.trebek.file_process import FileProcess

        FileProcess.invoke(
            agent_id=agent_id,
            file_id=file_id,
        )
        return
    
    if agent_type == AgentType.NURLAN:
        from graphs.nurlan.file_process import FileProcess
        FileProcess.invoke(
            agent_id=agent_id,
            file_id=file_id,
        )
        return

    if agent_type == AgentType.OLEG:
        from graphs.oleg.file_process import FileProcess
        FileProcess.invoke(
            agent_id=agent_id,
            file_id=file_id,
        )
        return

    if agent_type == AgentType.ELVIRA:
        from graphs.elvira.file_process import FileProcess
        FileProcess.invoke(
            agent_id=agent_id,
            file_id=file_id,
        )
        return
        
    if agent_type == AgentType.RECRUITER:
        from graphs.recruiter.file_process import FileProcess

        FileProcess.invoke(
            agent_id=agent_id,
            file_id=file_id,
        )
        return

    raise ValueError(f"Unknown agent type: {agent_type}")



def mass_process_file(agent_id: str, agent_type: str):

    if agent_type == AgentType.FURY:
        from graphs.fury.mass_process import MassFileProcess

        MassFileProcess.invoke(
            agent_id=agent_id,
        )
        return

    if agent_type == AgentType.ARTHUR:
        from graphs.arthur.mass_process import MassFileProcess

        MassFileProcess.invoke(
            agent_id=agent_id,
        )
        return
    
    if agent_type == AgentType.TREBEK:
        from graphs.trebek.mass_process import MassFileProcess

        MassFileProcess.invoke(
            agent_id=agent_id,
        )
        return
    
    if agent_type == AgentType.RECRUITER:
        from graphs.recruiter.mass_process import MassFileProcess
        
        MassFileProcess.invoke(
            agent_id=agent_id,
        )
        return

    if agent_type == AgentType.NURLAN:
        from graphs.nurlan.mass_process import MassFileProcess

        MassFileProcess.invoke(
            agent_id=agent_id,
        )
        return
    
    if agent_type == AgentType.OLEG:
        from graphs.oleg.mass_process import MassFileProcess

        MassFileProcess.invoke(
            agent_id=agent_id,
        )
        return
    
    raise ValueError(f"Unknown agent type: {agent_type}")

