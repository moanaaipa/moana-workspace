from contextlib import contextmanager, asynccontextmanager
import traceback
import asyncio
from fastapi import APIRouter
from pydantic import BaseModel

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import SQLAlchemyError

import logging

from typing import Any, Dict, List, Optional, Union

logger = logging.getLogger(__name__)

router = APIRouter()

# Pydantic models
class DatabaseConnection(BaseModel):
    dbType: str
    host: str
    port: str
    database: str
    username: str
    password: str
    ssl: Optional[bool] = True

class ConnectionResponse(BaseModel):
    success: bool
    error: Optional[str] = None
    message: Optional[str] = None

class Column(BaseModel):
    name: str
    type: str
    nullable: bool
    isPrimaryKey: bool
    isForeignKey: bool
    description: Optional[str] = None

class Table(BaseModel):
    name: str
    columns: List[Column]
    rowCount: int

class SchemaResponse(BaseModel):
    success: bool
    tables: Optional[List[Table]] = None
    error: Optional[str] = None

class SQLQueryRequest(BaseModel):
    query: str
    connection: DatabaseConnection

class SQLQueryResponse(BaseModel):
    success: bool
    data: Optional[List[Dict[str, Any]]] = None
    columns: Optional[List[str]] = None
    error: Optional[str] = None

# Database connection utilities
def get_connection_string(conn_details: DatabaseConnection) -> str:
    """Generate SQLAlchemy connection string from connection details."""
    db_type = conn_details.dbType.lower()
    
    if db_type == "postgresql":
        return f"postgresql://{conn_details.username}:{conn_details.password}@{conn_details.host}:{conn_details.port}/{conn_details.database}?connect_timeout=10"
    elif db_type == "mysql":
        ssl_args = "&ssl=true" if conn_details.ssl else ""
        return f"mysql+pymysql://{conn_details.username}:{conn_details.password}@{conn_details.host}:{conn_details.port}/{conn_details.database}?connect_timeout=10{ssl_args}"
    elif db_type == "mssql":
        return f"mssql+pyodbc://{conn_details.username}:{conn_details.password}@{conn_details.host}:{conn_details.port}/{conn_details.database}?driver=ODBC+Driver+17+for+SQL+Server&timeout=10"
    elif db_type == "oracle":
        # Oracle uses a different connection timeout mechanism
        return f"oracle+cx_oracle://{conn_details.username}:{conn_details.password}@{conn_details.host}:{conn_details.port}/?service_name={conn_details.database}"
    else:
        raise ValueError(f"Unsupported database type: {db_type}")

@contextmanager
def get_db_engine(conn_details: DatabaseConnection):
    """Context manager for database engine."""
    connection_string = get_connection_string(conn_details)
    engine = create_engine(connection_string, echo=False)
    try:
        yield engine
    finally:
        engine.dispose()

# Application-level timeout for connections
async def timeout_handler(seconds, coro):
    """Apply a timeout to the given coroutine."""
    try:
        return await asyncio.wait_for(coro, timeout=seconds)
    except asyncio.TimeoutError:
        raise TimeoutError("Connection timed out - the database may be behind a firewall or unreachable")

# Routes
@router.post("/api/data-analyst/test-connection", response_model=ConnectionResponse)
async def test_connection(conn_details: DatabaseConnection):
    try:
        # Create a connection string
        connection_string = get_connection_string(conn_details)
        
        # Define a coroutine for establishing connection
        async def establish_connection():
            engine = create_engine(connection_string, echo=False)
            try:
                # Test the connection without executing a query
                connection = engine.raw_connection()
                connection.close()
                return True
            finally:
                engine.dispose()
        
        # Apply a timeout at the application level (5 seconds)
        await timeout_handler(5, establish_connection())
                
        return ConnectionResponse(success=True, message="Connection successful")
    except TimeoutError as e:
        # Handle specific timeout exception
        logger.error(f"Connection timeout: {str(e)}")
        return ConnectionResponse(
            success=False, 
            error="Connection timed out after 5 seconds. This database appears to be behind a firewall. Please add our IP addresses to your database's allowlist."
        )
    except SQLAlchemyError as e:
        error_msg = str(e)
        logger.error(f"Database connection error: {error_msg}")
        
        # Check for specific PostgreSQL timeout error
        if "connection to server" in error_msg and ("timed out" in error_msg or "timeout expired" in error_msg):
            return ConnectionResponse(
                success=False, 
                error="Connection timed out. This database appears to be behind a firewall. Please add our IP addresses to your database's allowlist."
            )
        # Check for other common firewall-related errors
        elif any(term in error_msg.lower() for term in ["timeout", "connection refused", "could not connect"]):
            return ConnectionResponse(
                success=False, 
                error="Cannot connect to database server. This might be due to firewall restrictions."
            )
        
        return ConnectionResponse(success=False, error=error_msg)
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Unexpected error: {error_msg}")
        logger.error(traceback.format_exc())
        
        # Check if the exception message indicates a timeout or connectivity issue
        if any(term in error_msg.lower() for term in ["timeout", "timed out", "connection", "refused", "connect"]):
            return ConnectionResponse(
                success=False,
                error="Connection failed. This is likely due to a firewall restriction. Please add our IP addresses to your database's allowlist."
            )
        
        return ConnectionResponse(success=False, error="An unexpected error occurred")

@router.post("/api/data-analyst/analyze-schema", response_model=SchemaResponse)
async def analyze_schema(conn_details: DatabaseConnection):
    try:
        with get_db_engine(conn_details) as engine:
            inspector = inspect(engine)
            tables = []
            
            for table_name in inspector.get_table_names():
                # Get columns
                columns = []
                primary_keys = inspector.get_pk_constraint(table_name)['constrained_columns']
                foreign_keys = {fk['constrained_columns'][0]: fk for fk in inspector.get_foreign_keys(table_name)}
                
                for column in inspector.get_columns(table_name):
                    is_primary = column['name'] in primary_keys
                    is_foreign = column['name'] in foreign_keys
                    
                    columns.append(Column(
                        name=column['name'],
                        type=str(column['type']),
                        nullable=column['nullable'],
                        isPrimaryKey=is_primary,
                        isForeignKey=is_foreign
                    ))
                
                # Count rows
                with engine.connect() as connection:
                    result = connection.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                    row_count = result.scalar()
                
                tables.append(Table(
                    name=table_name,
                    columns=columns,
                    rowCount=row_count
                ))
            
            return SchemaResponse(success=True, tables=tables)
    except SQLAlchemyError as e:
        error_msg = str(e)
        logger.error(f"Schema analysis error: {error_msg}")
        return SchemaResponse(success=False, error=error_msg)
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        logger.error(traceback.format_exc())
        return SchemaResponse(success=False, error="An unexpected error occurred during schema analysis")

@router.post("/api/data-analyst/execute-sql", response_model=SQLQueryResponse)
async def execute_sql(request: SQLQueryRequest):
    try:
        with get_db_engine(request.connection) as engine:
            with engine.connect() as connection:
                result = connection.execute(text(request.query))
                
                if result.returns_rows:
                    # Get column names
                    columns = result.keys()
                    
                    # Convert rows to dictionaries
                    rows = [dict(zip(columns, row)) for row in result]
                    
                    return SQLQueryResponse(
                        success=True,
                        data=rows,
                        columns=list(columns)
                    )
                else:
                    return SQLQueryResponse(
                        success=True,
                        message="Query executed successfully. No results returned."
                    )
    except SQLAlchemyError as e:
        error_msg = str(e)
        logger.error(f"SQL execution error: {error_msg}")
        return SQLQueryResponse(success=False, error=error_msg)
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        logger.error(traceback.format_exc())
        return SQLQueryResponse(success=False, error="An unexpected error occurred during query execution")

# Text-to-SQL models and routes
class TextToSQLRequest(BaseModel):
    text: str
    connection_id: str  # Reference to a stored connection
    context: Optional[Dict[str, Any]] = None

class TextToSQLResponse(BaseModel):
    success: bool
    sql: Optional[str] = None
    explanation: Optional[str] = None
    error: Optional[str] = None

@router.post("/api/data-analyst/text-to-sql", response_model=TextToSQLResponse)
async def text_to_sql(request: TextToSQLRequest):
    # This would typically use an LLM to convert natural language to SQL
    # For now, we'll return a placeholder implementation
    try:
        # Retrieve connection details (in a real app, you'd get this from a database)
        # Here we're just simulating
        
        sample_query = "SELECT * FROM users LIMIT 10"
        
        return TextToSQLResponse(
            success=True,
            sql=sample_query,
            explanation="This query retrieves the first 10 users from the users table."
        )
    except Exception as e:
        logger.error(f"Text-to-SQL error: {str(e)}")
        return TextToSQLResponse(success=False, error="Failed to generate SQL query")