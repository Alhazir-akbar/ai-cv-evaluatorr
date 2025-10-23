"""
Redis log handler for streaming logs to frontend.
"""
import json
import logging
from datetime import datetime
from typing import Optional
from redis import Redis

from app.core.config import settings


class RedisLogHandler(logging.Handler):
    """
    Custom log handler that sends logs to Redis.
    Used for streaming logs to frontend in real-time.
    """
    
    def __init__(self, redis_client: Optional[Redis] = None):
        super().__init__()
        self.redis_client = redis_client or Redis.from_url(
            settings.REDIS_URL,
            decode_responses=True
        )
        self.log_key = 'celery_logs'
        self.max_logs = 500
        
    def emit(self, record: logging.LogRecord):
        """Emit a log record to Redis."""
        try:
            log_entry = {
                'timestamp': datetime.utcnow().isoformat() + 'Z',
                'level': record.levelname,
                'logger': record.name,
                'message': self.format(record),
                'job_id': getattr(record, 'job_id', None)
            }
            
            # Add to Redis list
            self.redis_client.lpush(self.log_key, json.dumps(log_entry))
            
            # Trim to keep only recent logs
            self.redis_client.ltrim(self.log_key, 0, self.max_logs - 1)
            
            # Set expiration (1 hour)
            self.redis_client.expire(self.log_key, 3600)
            
        except Exception as e:
            # Don't let logging errors break the application
            print(f"❌ Log handler error: {e}")


def setup_redis_logging():
    """
    Setup Redis log handler for the application.
    Call this during worker initialization.
    """
    try:
        redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)
        
        # Create handler
        redis_handler = RedisLogHandler(redis_client)
        redis_handler.setLevel(logging.INFO)
        
        # Format
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        redis_handler.setFormatter(formatter)
        
        # Add to root logger
        root_logger = logging.getLogger()
        root_logger.addHandler(redis_handler)
        
        print(" Redis log handler initialized")
        
    except Exception as e:
        print(f"❌ Failed to setup Redis logging: {e}")
