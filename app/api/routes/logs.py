"""
Logs API routes for streaming logs to frontend.
"""
import json
import logging
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Query
from redis import Redis

from app.core.config import settings

router = APIRouter()

# Try to initialize Redis client
redis_client = None
try:
    redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1)
    redis_client.ping()  # Test connection
except Exception as e:
    logging.warning(f" Redis not available for logs: {e}. Will use in-memory logging.")
    redis_client = None

# In-memory log buffer for when Redis is unavailable
memory_logs = []
MAX_MEMORY_LOGS = 500


def add_log_to_memory(level: str, message: str, source: str = "system"):
    """Add log entry to in-memory buffer"""
    global memory_logs
    
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "level": level,
        "message": message,
        "source": source
    }
    
    memory_logs.insert(0, log_entry)  # Insert at beginning (newest first)
    
    # Keep only last MAX_MEMORY_LOGS entries
    if len(memory_logs) > MAX_MEMORY_LOGS:
        memory_logs = memory_logs[:MAX_MEMORY_LOGS]


@router.get("/logs/recent")
async def get_recent_logs(
    limit: int = Query(default=100, ge=1, le=500),
    since_timestamp: Optional[str] = Query(default=None)
):
    """
    Get recent logs from Redis or memory buffer (fallback).
    
    - **limit**: Maximum number of logs to return (1-500)
    - **since_timestamp**: Optional ISO timestamp to get logs after this time
    
    Returns list of log entries with timestamp, level, and message.
    """
    try:
        parsed_logs = []
        source = "unknown"
        
        # Try Redis first
        if redis_client:
            try:
                # Get logs from Redis
                log_entries = redis_client.lrange('celery_logs', 0, limit - 1)
                
                # Parse JSON logs
                for log_str in log_entries:
                    try:
                        log_entry = json.loads(log_str)
                        
                        # Filter by timestamp if provided
                        if since_timestamp and log_entry.get('timestamp', '') <= since_timestamp:
                            continue
                            
                        parsed_logs.append(log_entry)
                    except json.JSONDecodeError:
                        continue
                
                # Reverse to show oldest first (Redis LPUSH makes newest first)
                parsed_logs.reverse()
                source = "redis"
                
                return {
                    "logs": parsed_logs,
                    "count": len(parsed_logs),
                    "source": source,
                    "total_available": redis_client.llen('celery_logs')
                }
            except Exception as redis_error:
                logging.warning(f"Redis read error: {redis_error}")
                # Fall through to memory buffer
        
        # Fallback to memory buffer
        parsed_logs = memory_logs[:limit]
        
        # Filter by timestamp if provided
        if since_timestamp:
            parsed_logs = [log for log in parsed_logs if log.get('timestamp', '') > since_timestamp]
        
        source = "memory"
        
        # Add system status log ONLY if memory buffer is completely empty (first time)
        if len(memory_logs) == 0:
            add_log_to_memory("WARNING", "⚠ Redis unavailable. Using in-memory logging (limited to 500 entries)", "system")
            add_log_to_memory("INFO", "✅ Application running in degraded mode", "system")
            parsed_logs = memory_logs[:limit]
        
        return {
            "logs": parsed_logs,
            "count": len(parsed_logs),
            "source": source,
            "total_available": len(memory_logs),
            "redis_available": False
        }
        
    except Exception as e:
        logging.error(f"Log retrieval error: {e}")
        return {
            "logs": [{
                "timestamp": datetime.utcnow().isoformat(),
                "level": "ERROR",
                "message": f"❌ Failed to retrieve logs: {str(e)}",
                "source": "system"
            }],
            "count": 1,
            "source": "error",
            "error": str(e)
        }


@router.post("/logs/add")
async def add_log(level: str, message: str, source: str = "app"):
    """
    Add a log entry (for internal use by evaluation tasks).
    
    - **level**: Log level (INFO, WARNING, ERROR, etc.)
    - **message**: Log message
    - **source**: Source of log (app, worker, system, etc.)
    """
    try:
        # Add to memory buffer
        add_log_to_memory(level, message, source)
        
        # Try to add to Redis if available
        if redis_client:
            try:
                log_entry = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "level": level,
                    "message": message,
                    "source": source
                }
                redis_client.lpush('celery_logs', json.dumps(log_entry))
            except:
                pass  # Silently fail if Redis unavailable
        
        return {"status": "success"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@router.delete("/logs/clear")
async def clear_logs():
    """
    Clear all logs from Redis and memory buffer.
    Use with caution - this will delete all stored logs.
    """
    global memory_logs
    
    try:
        deleted_count = 0
        
        # Clear Redis if available
        if redis_client:
            try:
                deleted_count = redis_client.delete('celery_logs')
            except:
                pass
        
        # Clear memory buffer
        memory_logs = []
        
        return {
            "status": "success",
            "deleted_count": deleted_count,
            "message": "Logs cleared successfully"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
