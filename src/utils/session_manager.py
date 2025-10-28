"""Session management for chat conversations."""

import json
import logging
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import redis
from redis.exceptions import RedisError

from ..config import config

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages chat sessions with Redis backend and in-memory fallback."""
    
    def __init__(self):
        """Initialize session manager."""
        self.redis_client = None
        self.memory_store = {}  # Fallback in-memory store
        
        # Try to connect to Redis
        if config.REDIS_URL:
            try:
                self.redis_client = redis.from_url(config.REDIS_URL)
                # Test connection
                self.redis_client.ping()
                logger.info("Connected to Redis for session management")
            except (RedisError, Exception) as e:
                logger.warning(f"Redis connection failed, using in-memory store: {e}")
                self.redis_client = None
    
    def create_session(self, user_type: str = "human") -> str:
        """
        Create a new chat session.
        
        Args:
            user_type: Type of user (human or agent)
            
        Returns:
            Session ID
        """
        session_id = str(uuid.uuid4())
        session_data = {
            "session_id": session_id,
            "user_type": user_type,
            "created_at": datetime.now().isoformat(),
            "last_activity": datetime.now().isoformat(),
            "message_count": 0,
            "status": "active"
        }
        
        self._store_session(session_id, session_data)
        logger.info(f"Created new session {session_id} for {user_type}")
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get session data.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session data or None if not found
        """
        try:
            if self.redis_client:
                data = self.redis_client.get(f"session:{session_id}")
                if data:
                    return json.loads(data)
            else:
                return self.memory_store.get(session_id)
        except Exception as e:
            logger.error(f"Error getting session {session_id}: {e}")
            return None
    
    def update_session(self, session_id: str, updates: Dict[str, Any]) -> bool:
        """
        Update session data.
        
        Args:
            session_id: Session identifier
            updates: Data to update
            
        Returns:
            True if successful
        """
        try:
            session_data = self.get_session(session_id)
            if not session_data:
                return False
            
            # Update fields
            session_data.update(updates)
            session_data["last_activity"] = datetime.now().isoformat()
            
            self._store_session(session_id, session_data)
            return True
        except Exception as e:
            logger.error(f"Error updating session {session_id}: {e}")
            return False
    
    def delete_session(self, session_id: str) -> bool:
        """
        Delete a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if successful
        """
        try:
            if self.redis_client:
                self.redis_client.delete(f"session:{session_id}")
            else:
                self.memory_store.pop(session_id, None)
            
            logger.info(f"Deleted session {session_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting session {session_id}: {e}")
            return False
    
    def is_session_valid(self, session_id: str) -> bool:
        """
        Check if a session is still valid (not expired).
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if session is valid
        """
        session_data = self.get_session(session_id)
        if not session_data:
            return False
        
        # Check if session has expired
        last_activity = datetime.fromisoformat(session_data["last_activity"])
        expiry_time = last_activity + timedelta(seconds=config.SESSION_TIMEOUT)
        
        if datetime.now() > expiry_time:
            logger.info(f"Session {session_id} has expired")
            self.delete_session(session_id)
            return False
        
        return True
    
    def cleanup_expired_sessions(self) -> int:
        """
        Clean up expired sessions.
        
        Returns:
            Number of sessions cleaned up
        """
        cleaned_count = 0
        
        try:
            if self.redis_client:
                # Get all session keys
                keys = self.redis_client.keys("session:*")
                for key in keys:
                    session_id = key.decode().replace("session:", "")
                    if not self.is_session_valid(session_id):
                        cleaned_count += 1
            else:
                # Clean up in-memory store
                expired_sessions = []
                for session_id, session_data in self.memory_store.items():
                    if not self.is_session_valid(session_id):
                        expired_sessions.append(session_id)
                
                for session_id in expired_sessions:
                    del self.memory_store[session_id]
                    cleaned_count += 1
            
            if cleaned_count > 0:
                logger.info(f"Cleaned up {cleaned_count} expired sessions")
            
        except Exception as e:
            logger.error(f"Error cleaning up sessions: {e}")
        
        return cleaned_count
    
    def get_session_stats(self) -> Dict[str, Any]:
        """
        Get session statistics.
        
        Returns:
            Dictionary with session statistics
        """
        try:
            if self.redis_client:
                keys = self.redis_client.keys("session:*")
                total_sessions = len(keys)
            else:
                total_sessions = len(self.memory_store)
            
            return {
                "total_sessions": total_sessions,
                "backend": "redis" if self.redis_client else "memory",
                "session_timeout": config.SESSION_TIMEOUT
            }
        except Exception as e:
            logger.error(f"Error getting session stats: {e}")
            return {"error": str(e)}
    
    def _store_session(self, session_id: str, session_data: Dict[str, Any]):
        """Store session data in backend."""
        try:
            if self.redis_client:
                # Store in Redis with expiration
                self.redis_client.setex(
                    f"session:{session_id}",
                    config.SESSION_TIMEOUT,
                    json.dumps(session_data)
                )
            else:
                # Store in memory
                self.memory_store[session_id] = session_data
        except Exception as e:
            logger.error(f"Error storing session {session_id}: {e}")
            raise


# Global session manager instance
session_manager = SessionManager()
