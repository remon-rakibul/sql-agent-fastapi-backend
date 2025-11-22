"""LangGraph workflow node functions for SQL agent."""
from langgraph.graph import MessagesState
from langchain.chat_models import init_chat_model
from langchain.messages import AIMessage
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from typing import Literal
import os
from app.core.config import settings

# Ensure OPENAI_API_KEY is set in environment
if not os.environ.get("OPENAI_API_KEY"):
    os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY


def create_sql_workflow_nodes(db, llm=None):
    """Create SQL workflow node functions.
    
    Args:
        db: SQLDatabase instance
        llm: Language model instance (defaults to gpt-4o-mini)
    
    Returns:
        Dictionary of node functions and tools
    """
    if llm is None:
        llm = init_chat_model("gpt-4o-mini")
    
    # Initialize the toolkit
    toolkit = SQLDatabaseToolkit(db=db, llm=llm)
    
    # Get the tools
    tools = toolkit.get_tools()
    
    # Get specific tools
    get_schema_tool = next(tool for tool in tools if tool.name == "sql_db_schema")
    run_query_tool = next(tool for tool in tools if tool.name == "sql_db_query")
    list_tables_tool = next(tool for tool in tools if tool.name == "sql_db_list_tables")
    
    # Create system prompts
    generate_query_system_prompt = """
You are an agent designed to interact with a SQL database.
Given an input question, create a syntactically correct {dialect} query to run,
then look at the results of the query and return the answer. Unless the user
specifies a specific number of examples they wish to obtain, always limit your
query to at most {top_k} results.

You can order the results by a relevant column to return the most interesting
examples in the database. Never query for all the columns from a specific table,
only ask for the relevant columns given the question.

DO NOT make any DML statements (INSERT, UPDATE, DELETE, DROP etc.) to the database.
""".format(
        dialect=db.dialect,
        top_k=settings.SQL_TOP_K,
    )
    
    check_query_system_prompt = """
You are a SQL expert with a strong attention to detail.
Double check the {dialect} query for common mistakes, including:
- Using NOT IN with NULL values
- Using UNION when UNION ALL should have been used
- Using BETWEEN for exclusive ranges
- Data type mismatch in predicates
- Properly quoting identifiers
- Using the correct number of arguments for functions
- Casting to the correct data type
- Using the proper columns for joins

If there are any of the above mistakes, rewrite the query. If there are no mistakes,
just reproduce the original query.

You will call the appropriate tool to execute the query after running this check.
""".format(dialect=db.dialect)
    
    # Node functions
    def list_tables(state: MessagesState):
        """List all tables in the database."""
        tool_call = {
            "name": "sql_db_list_tables",
            "args": {},
            "id": "list_tables_call",
            "type": "tool_call",
        }
        tool_call_message = AIMessage(content="", tool_calls=[tool_call])
        
        tool_message = list_tables_tool.invoke(tool_call)
        response = AIMessage(f"Available tables: {tool_message.content}")
        
        return {"messages": [tool_call_message, tool_message, response]}
    
    def call_get_schema(state: MessagesState):
        """Force model to get schema for relevant tables."""
        llm_with_tools = llm.bind_tools([get_schema_tool], tool_choice="any")
        response = llm_with_tools.invoke(state["messages"])
        
        return {"messages": [response]}
    
    def generate_query(state: MessagesState):
        """Generate SQL query based on user question and schema."""
        system_message = {
            "role": "system",
            "content": generate_query_system_prompt,
        }
        # We do not force a tool call here, to allow the model to
        # respond naturally when it obtains the solution.
        llm_with_tools = llm.bind_tools([run_query_tool])
        response = llm_with_tools.invoke([system_message] + state["messages"])
        
        return {"messages": [response]}
    
    def check_query(state: MessagesState):
        """Check and potentially rewrite the SQL query."""
        system_message = {
            "role": "system",
            "content": check_query_system_prompt,
        }
        
        # Generate an artificial user message to check
        tool_call = state["messages"][-1].tool_calls[0]
        user_message = {"role": "user", "content": tool_call["args"]["query"]}
        llm_with_tools = llm.bind_tools([run_query_tool], tool_choice="any")
        response = llm_with_tools.invoke([system_message, user_message])
        response.id = state["messages"][-1].id
        
        return {"messages": [response]}
    
    def should_continue(state: MessagesState) -> Literal["__end__", "check_query"]:
        """Decide whether to continue with query execution."""
        messages = state["messages"]
        last_message = messages[-1]
        if not last_message.tool_calls:
            return "__end__"
        else:
            return "check_query"
    
    return {
        "list_tables": list_tables,
        "call_get_schema": call_get_schema,
        "generate_query": generate_query,
        "check_query": check_query,
        "should_continue": should_continue,
        "tools": {
            "get_schema_tool": get_schema_tool,
            "run_query_tool": run_query_tool,
        }
    }

