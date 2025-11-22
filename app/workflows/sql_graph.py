"""LangGraph workflow builder for SQL agent."""
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg_pool import AsyncConnectionPool
from langchain.chat_models import init_chat_model
from app.workflows.nodes import create_sql_workflow_nodes
from app.core.config import settings
from app.utils.db_uri import normalize_db_uri_for_asyncpg


def build_sql_graph(db, checkpointer, llm=None):
    """Build a LangGraph SQL agent workflow with the given database and checkpointer.
    
    Args:
        db: SQLDatabase instance
        checkpointer: AsyncPostgresSaver checkpointer instance
        llm: Language model instance (defaults to gpt-4o-mini)
    
    Returns:
        Compiled LangGraph workflow with checkpointer
    """
    if llm is None:
        llm = init_chat_model("gpt-4o-mini")
    
    # Create workflow nodes
    nodes = create_sql_workflow_nodes(db, llm)
    
    # Get tools
    get_schema_tool = nodes["tools"]["get_schema_tool"]
    run_query_tool = nodes["tools"]["run_query_tool"]
    
    # Build workflow graph
    workflow = StateGraph(MessagesState)
    
    # Add nodes
    workflow.add_node("list_tables", nodes["list_tables"])
    workflow.add_node("call_get_schema", nodes["call_get_schema"])
    workflow.add_node("get_schema", ToolNode([get_schema_tool], name="get_schema"))
    workflow.add_node("generate_query", nodes["generate_query"])
    workflow.add_node("check_query", nodes["check_query"])
    workflow.add_node("run_query", ToolNode([run_query_tool], name="run_query"))
    
    # Add edges
    workflow.add_edge(START, "list_tables")
    workflow.add_edge("list_tables", "call_get_schema")
    workflow.add_edge("call_get_schema", "get_schema")
    workflow.add_edge("get_schema", "generate_query")
    workflow.add_conditional_edges(
        "generate_query",
        nodes["should_continue"],
        {
            "__end__": END,
            "check_query": "check_query"
        }
    )
    workflow.add_edge("check_query", "run_query")
    workflow.add_edge("run_query", "generate_query")
    
    # Compile workflow WITH checkpointer (required for checkpointing to work)
    graph = workflow.compile(checkpointer=checkpointer)
    
    return graph


async def get_checkpointer():
    """Get AsyncPostgresSaver checkpointer instance for true async support.
    
    Returns an AsyncPostgresSaver that works with astream_events for token-level streaming.
    """
    # Normalize DB URI - remove sslmode and convert to proper format
    normalized_db_uri = normalize_db_uri_for_asyncpg(settings.DATABASE_URL)
    
    # Convert to plain postgresql:// for psycopg (AsyncPostgresSaver uses psycopg3)
    db_uri = normalized_db_uri.replace("postgresql+asyncpg://", "postgresql://")
    
    # Create async connection pool
    connection_kwargs = {
        "autocommit": True,
        "prepare_threshold": 0,
    }
    
    pool = AsyncConnectionPool(
        conninfo=db_uri,
        max_size=20,
        kwargs=connection_kwargs
    )
    
    # Create AsyncPostgresSaver with the pool
    checkpointer = AsyncPostgresSaver(pool)
    await checkpointer.setup()
    
    return checkpointer

