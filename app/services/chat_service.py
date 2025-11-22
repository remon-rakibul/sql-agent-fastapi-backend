"""Chat service for SQL agent workflow orchestration."""
from typing import AsyncGenerator, Optional
import uuid
from langchain_core.messages import convert_to_messages
from app.services.sql_db_service import get_sql_db_service
from app.workflows.sql_graph import build_sql_graph, get_checkpointer
from app.core.config import settings


class ChatService:
    """Service for managing chat interactions with SQL agent workflow."""
    
    def __init__(self):
        self.sql_db_service = get_sql_db_service()
    
    def get_graph(self, checkpointer):
        """Get a SQL agent graph with checkpointer.
        
        Args:
            checkpointer: AsyncPostgresSaver checkpointer instance (required)
            
        Returns:
            Compiled LangGraph workflow
        """
        # Get SQL database instance
        db = self.sql_db_service.get_database()
        
        # Build graph WITH checkpointer
        graph = build_sql_graph(
            db=db,
            checkpointer=checkpointer
        )
        
        return graph
    
    async def stream_chat(
        self,
        message: str,
        user_id: Optional[int] = None,
        thread_id: Optional[str] = None
    ) -> AsyncGenerator[dict, None]:
        """Stream chat response from SQL agent workflow with token-by-token streaming.
        
        Yields:
            Dict with keys: type ('token', 'done', 'error'), content, thread_id
        """
        try:
            # Prepare config with thread_id
            if thread_id is None:
                thread_id = str(uuid.uuid4())
            
            # Get AsyncPostgresSaver for true async streaming support
            checkpointer = await get_checkpointer()
            
            # Build graph WITH checkpointer
            graph = self.get_graph(checkpointer=checkpointer)
            
            # Prepare input
            input_messages = convert_to_messages([{"role": "user", "content": message}])
            
            config = {
                "configurable": {"thread_id": thread_id},
                "recursion_limit": 50  # Prevent infinite loops
            }
            
            # Use astream_events for TRUE token-by-token streaming
            full_content = ""
            
            async for event in graph.astream_events(
                {"messages": input_messages},
                config=config,
                version="v1"
            ):
                metadata = event.get("metadata", {})
                node_name = metadata.get("langgraph_node", "")
                
                # Listen for LLM token streaming events
                if event["event"] == "on_chat_model_stream":
                    # Stream from generate_query (final answer generation)
                    if node_name == "generate_query":
                        content = event["data"]["chunk"].content
                        if content:
                            full_content += content
                            yield {
                                "type": "token",
                                "content": content,
                                "thread_id": thread_id
                            }
            
            # Yield completion
            yield {
                "type": "done",
                "content": full_content,
                "thread_id": thread_id
            }
            
        except Exception as e:
            import traceback
            error_str = str(e)
            
            # Check for incomplete tool call sequence error
            if "tool_calls" in error_str and "tool_call_id" in error_str:
                error_detail = (
                    f"Checkpoint contains incomplete tool call sequence. "
                    f"This usually happens when a conversation was interrupted.\n\n"
                    f"SOLUTION: Use a new thread_id (leave empty or generate a new UUID) "
                    f"or clear the checkpoint for thread_id: {thread_id}\n\n"
                    f"Original error: {error_str}\n{traceback.format_exc()}"
                )
            else:
                error_detail = f"{error_str}\n{traceback.format_exc()}"
            
            yield {
                "type": "error",
                "content": error_detail,
                "thread_id": thread_id if 'thread_id' in locals() else None
            }


def get_chat_service() -> ChatService:
    """Get chat service instance."""
    return ChatService()

