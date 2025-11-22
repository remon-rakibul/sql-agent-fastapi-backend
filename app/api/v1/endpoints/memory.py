"""Memory management endpoints for deleting checkpoints."""
from fastapi import APIRouter, Depends, HTTPException, status, Path
from sqlalchemy.orm import Session
from urllib.parse import urlparse, urlunparse
import psycopg
from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.core.config import settings
from app.models.database import User, ChatThread
from app.models.schemas import DeleteThreadMemoryResponse, DeleteAllMemoryResponse

router = APIRouter(prefix="/memory", tags=["memory"])


def get_psycopg_connection_string():
    """Convert DATABASE_URL to format suitable for psycopg.connect().
    
    psycopg.connect() expects postgresql:// or postgresql+psycopg:// format
    and doesn't handle query parameters like sslmode well.
    """
    db_url = settings.DATABASE_URL
    
    # Parse the URL
    parsed = urlparse(db_url)
    
    # Remove driver prefix if present (postgresql+psycopg:// -> postgresql://)
    if parsed.scheme.startswith("postgresql+"):
        scheme = "postgresql"
    else:
        scheme = parsed.scheme
    
    # Remove query parameters (like sslmode) as psycopg handles SSL differently
    clean_url = urlunparse((
        scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        "",  # Remove query string
        parsed.fragment
    ))
    
    return clean_url


@router.delete("/{thread_id}", response_model=DeleteThreadMemoryResponse)
async def delete_thread_memory(
    thread_id: str = Path(..., description="Thread ID to delete memory for"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete memory (checkpoints) for a specific thread.
    
    This endpoint deletes all checkpoints, checkpoint_writes, and checkpoint_blobs
    associated with the given thread_id. It also verifies that the thread belongs
    to the current user for security.
    """
    # Verify thread belongs to user
    thread = db.query(ChatThread).filter(
        ChatThread.thread_id == thread_id,
        ChatThread.user_id == current_user.id
    ).first()
    
    if not thread:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Thread {thread_id} not found or doesn't belong to you"
        )
    
    try:
        # Connect to the database using normalized connection string
        conn_string = get_psycopg_connection_string()
        with psycopg.connect(conn_string) as conn:
            with conn.cursor() as cursor:
                # Execute deletion queries for all checkpoint-related tables
                cursor.execute("DELETE FROM checkpoints WHERE thread_id = %s", (thread_id,))
                checkpoints_deleted = cursor.rowcount
                
                cursor.execute("DELETE FROM checkpoint_writes WHERE thread_id = %s", (thread_id,))
                writes_deleted = cursor.rowcount
                
                cursor.execute("DELETE FROM checkpoint_blobs WHERE thread_id = %s", (thread_id,))
                blobs_deleted = cursor.rowcount
                
                conn.commit()
        
        return {
            "message": f"Memory deleted successfully for thread {thread_id}",
            "thread_id": thread_id,
            "deleted": {
                "checkpoints": checkpoints_deleted,
                "checkpoint_writes": writes_deleted,
                "checkpoint_blobs": blobs_deleted
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting thread memory: {str(e)}"
        )


@router.delete("", response_model=DeleteAllMemoryResponse)
async def delete_all_memory(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete all memory (checkpoints) for the current user.
    
    This endpoint deletes all checkpoints, checkpoint_writes, and checkpoint_blobs
    associated with all threads belonging to the current user.
    """
    try:
        # Get all thread IDs for the current user
        user_threads = db.query(ChatThread).filter(
            ChatThread.user_id == current_user.id
        ).all()
        
        thread_ids = [thread.thread_id for thread in user_threads]
        
        if not thread_ids:
            return {
                "message": "No memory found to delete",
                "deleted": {
                    "checkpoints": 0,
                    "checkpoint_writes": 0,
                    "checkpoint_blobs": 0,
                    "threads": 0
                }
            }
        
        # Connect to the database using normalized connection string
        conn_string = get_psycopg_connection_string()
        with psycopg.connect(conn_string) as conn:
            with conn.cursor() as cursor:
                # Delete checkpoints for all user's threads
                placeholders = ','.join(['%s'] * len(thread_ids))
                cursor.execute(
                    f"DELETE FROM checkpoints WHERE thread_id IN ({placeholders})",
                    tuple(thread_ids)
                )
                checkpoints_deleted = cursor.rowcount
                
                cursor.execute(
                    f"DELETE FROM checkpoint_writes WHERE thread_id IN ({placeholders})",
                    tuple(thread_ids)
                )
                writes_deleted = cursor.rowcount
                
                cursor.execute(
                    f"DELETE FROM checkpoint_blobs WHERE thread_id IN ({placeholders})",
                    tuple(thread_ids)
                )
                blobs_deleted = cursor.rowcount
                
                conn.commit()
        
        return {
            "message": f"All memory deleted successfully for user {current_user.email}",
            "deleted": {
                "checkpoints": checkpoints_deleted,
                "checkpoint_writes": writes_deleted,
                "checkpoint_blobs": blobs_deleted,
                "threads": len(thread_ids)
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting memory: {str(e)}"
        )

