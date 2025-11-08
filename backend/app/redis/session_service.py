import json
import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import redis
from redis.exceptions import RedisError
import logging

logger = logging.getLogger(__name__)


class SessionService:
    def __init__(self, host: str = 'localhost', port: int = 6379, 
                 password: str = None, db: int = 0, 
                 session_ttl: int = 3600):
        """
        Initialize Session Service
        
        Args:
            host: Redis host
            port: Redis port
            password: Redis password
            db: Redis database number
            session_ttl: Session time-to-live in seconds (default: 1 hour)
        """
        self.redis_client = redis.Redis(
            host=host,
            port=port,
            password=password,
            db=db,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
            retry_on_timeout=True
        )
        self.session_ttl = session_ttl
        self.session_prefix = "session:"
        self.user_sessions_prefix = "user_sessions:"

    def _ping(self) -> bool:
        """Check Redis connection"""
        try:
            return self.redis_client.ping()
        except RedisError:
            logger.error("Redis connection failed")
            return False

    def create_session(self, user_id: str, session_data: Dict[str, Any]) -> Optional[str]:
        """
        Create a new session
        
        Args:
            user_id: User identifier
            session_data: Session data to store
            
        Returns:
            Session ID or None if failed
        """
        try:
            if not self._ping():
                return None

            session_id = str(uuid.uuid4())
            session_key = f"{self.session_prefix}{session_id}"
            user_sessions_key = f"{self.user_sessions_prefix}{user_id}"

            # Prepare session data
            session_data.update({
                'session_id': session_id,
                'user_id': user_id,
                'created_at': datetime.now().isoformat(),
                'last_accessed': datetime.now().isoformat()
            })

            # Store session data
            pipeline = self.redis_client.pipeline()
            pipeline.setex(
                session_key,
                self.session_ttl,
                json.dumps(session_data)
            )
            
            # Add to user's sessions set
            pipeline.sadd(user_sessions_key, session_id)
            pipeline.expire(user_sessions_key, self.session_ttl)
            
            pipeline.execute()
            
            logger.info(f"Session created for user {user_id}: {session_id}")
            return session_id
            
        except RedisError as e:
            logger.error(f"Failed to create session: {e}")
            return None

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve session data
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session data or None if not found
        """
        try:
            if not self._ping():
                return None

            session_key = f"{self.session_prefix}{session_id}"
            session_data = self.redis_client.get(session_key)
            
            if session_data:
                # Update last accessed time and extend TTL
                data = json.loads(session_data)
                data['last_accessed'] = datetime.now().isoformat()
                
                self.redis_client.setex(
                    session_key,
                    self.session_ttl,
                    json.dumps(data)
                )
                
                return data
            return None
            
        except (RedisError, json.JSONDecodeError) as e:
            logger.error(f"Failed to get session {session_id}: {e}")
            return None

    def get_active_sessions_count(self, user_id: str = None) -> int:
        """
        Get count of active sessions
        
        Args:
            user_id: Optional user ID to get count for specific user
            
        Returns:
            Number of active sessions
        """
        try:
            if not self._ping():
                return 0

            if user_id:
                # Count sessions for specific user
                user_sessions_key = f"{self.user_sessions_prefix}{user_id}"
                session_ids = self.redis_client.smembers(user_sessions_key)
                
                # Filter valid sessions
                valid_count = 0
                for session_id in session_ids:
                    session_key = f"{self.session_prefix}{session_id}"
                    if self.redis_client.exists(session_key):
                        valid_count += 1
                
                return valid_count
            else:
                # Count all sessions using pattern (be careful with large datasets)
                pattern = f"{self.session_prefix}*"
                keys = self.redis_client.keys(pattern)
                return len(keys)
                
        except RedisError as e:
            logger.error(f"Failed to get active sessions count: {e}")
            return 0

    def terminate_session(self, session_id: str) -> bool:
        """
        Terminate a specific session
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not self._ping():
                return False

            session_key = f"{self.session_prefix}{session_id}"
            
            # Get session data to find user_id
            session_data = self.redis_client.get(session_key)
            if session_data:
                data = json.loads(session_data)
                user_id = data.get('user_id')
                
                pipeline = self.redis_client.pipeline()
                # Remove session
                pipeline.delete(session_key)
                
                # Remove from user's sessions set
                if user_id:
                    user_sessions_key = f"{self.user_sessions_prefix}{user_id}"
                    pipeline.srem(user_sessions_key, session_id)
                
                pipeline.execute()
                
                logger.info(f"Session terminated: {session_id}")
                return True
            return False
            
        except RedisError as e:
            logger.error(f"Failed to terminate session {session_id}: {e}")
            return False

    def terminate_user_sessions(self, user_id: str) -> bool:
        """
        Terminate all sessions for a user
        
        Args:
            user_id: User identifier
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not self._ping():
                return False

            user_sessions_key = f"{self.user_sessions_prefix}{user_id}"
            session_ids = self.redis_client.smembers(user_sessions_key)
            
            pipeline = self.redis_client.pipeline()
            
            # Remove all session keys
            for session_id in session_ids:
                session_key = f"{self.session_prefix}{session_id}"
                pipeline.delete(session_key)
            
            # Remove user sessions set
            pipeline.delete(user_sessions_key)
            pipeline.execute()
            
            logger.info(f"All sessions terminated for user: {user_id}")
            return True
            
        except RedisError as e:
            logger.error(f"Failed to terminate sessions for user {user_id}: {e}")
            return False

    def update_session_data(self, session_id: str, updates: Dict[str, Any]) -> bool:
        """
        Update specific fields in session data
        
        Args:
            session_id: Session identifier
            updates: Dictionary with fields to update
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not self._ping():
                return False

            session_key = f"{self.session_prefix}{session_id}"
            session_data = self.redis_client.get(session_key)
            
            if session_data:
                data = json.loads(session_data)
                data.update(updates)
                data['last_accessed'] = datetime.now().isoformat()
                
                self.redis_client.setex(
                    session_key,
                    self.session_ttl,
                    json.dumps(data)
                )
                return True
            return False
            
        except (RedisError, json.JSONDecodeError) as e:
            logger.error(f"Failed to update session {session_id}: {e}")
            return False

    def cleanup_expired_sessions(self) -> int:
        """
        Clean up expired sessions from user sessions sets
        Returns number of cleaned sessions
        """
        try:
            if not self._ping():
                return 0

            cleaned_count = 0
            user_sessions_keys = self.redis_client.keys(f"{self.user_sessions_prefix}*")
            
            for user_key in user_sessions_keys:
                session_ids = self.redis_client.smembers(user_key)
                expired_sessions = []
                
                for session_id in session_ids:
                    session_key = f"{self.session_prefix}{session_id}"
                    if not self.redis_client.exists(session_key):
                        expired_sessions.append(session_id)
                
                if expired_sessions:
                    self.redis_client.srem(user_key, *expired_sessions)
                    cleaned_count += len(expired_sessions)
            
            return cleaned_count
            
        except RedisError as e:
            logger.error(f"Failed to cleanup expired sessions: {e}")
            return 0