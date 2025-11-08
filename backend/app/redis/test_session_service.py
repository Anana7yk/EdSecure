import unittest
from unittest.mock import Mock, patch
import json
from session_service import SessionService


class TestSessionService(unittest.TestCase):
    
    def setUp(self):
        self.session_service = SessionService(session_ttl=3600)
        self.user_id = "test_user_123"
        self.session_data = {
            "username": "testuser",
            "email": "test@example.com"
        }
    
    @patch('session_service.redis.Redis')
    def test_create_session_success(self, mock_redis):
        # Mock Redis client
        mock_client = Mock()
        mock_client.ping.return_value = True
        mock_client.pipeline.return_value = mock_client
        self.session_service.redis_client = mock_client
        
        session_id = self.session_service.create_session(
            self.user_id, self.session_data
        )
        
        self.assertIsNotNone(session_id)
        self.assertEqual(mock_client.setex.call_count, 1)
        self.assertEqual(mock_client.sadd.call_count, 1)
        self.assertEqual(mock_client.expire.call_count, 1)
        self.assertEqual(mock_client.execute.call_count, 1)
    
    @patch('session_service.redis.Redis')
    def test_create_session_redis_down(self, mock_redis):
        mock_client = Mock()
        mock_client.ping.return_value = False
        self.session_service.redis_client = mock_client
        
        session_id = self.session_service.create_session(
            self.user_id, self.session_data
        )
        
        self.assertIsNone(session_id)
    
    @patch('session_service.redis.Redis')
    def test_get_session_success(self, mock_redis):
        mock_client = Mock()
        expected_data = {
            "session_id": "test_session",
            "user_id": self.user_id,
            "username": "testuser",
            "created_at": "2023-01-01T00:00:00"
        }
        
        mock_client.ping.return_value = True
        mock_client.get.return_value = json.dumps(expected_data)
        self.session_service.redis_client = mock_client
        
        result = self.session_service.get_session("test_session")
        
        self.assertIsNotNone(result)
        self.assertEqual(result["user_id"], self.user_id)
        self.assertEqual(mock_client.setex.call_count, 1)
    
    @patch('session_service.redis.Redis')
    def test_get_session_not_found(self, mock_redis):
        mock_client = Mock()
        mock_client.ping.return_value = True
        mock_client.get.return_value = None
        self.session_service.redis_client = mock_client
        
        result = self.session_service.get_session("non_existent")
        
        self.assertIsNone(result)
    
    @patch('session_service.redis.Redis')
    def test_terminate_session_success(self, mock_redis):
        mock_client = Mock()
        session_data = {
            "session_id": "test_session",
            "user_id": self.user_id
        }
        
        mock_client.ping.return_value = True
        mock_client.get.return_value = json.dumps(session_data)
        mock_client.pipeline.return_value = mock_client
        self.session_service.redis_client = mock_client
        
        result = self.session_service.terminate_session("test_session")
        
        self.assertTrue(result)
        self.assertEqual(mock_client.delete.call_count, 1)
        self.assertEqual(mock_client.srem.call_count, 1)
    
    @patch('session_service.redis.Redis')
    def test_get_active_sessions_count(self, mock_redis):
        mock_client = Mock()
        mock_client.ping.return_value = True
        mock_client.smembers.return_value = {"sess1", "sess2"}
        mock_client.exists.side_effect = [True, False]  # One valid, one expired
        self.session_service.redis_client = mock_client
        
        count = self.session_service.get_active_sessions_count(self.user_id)
        
        self.assertEqual(count, 1)
    
    @patch('session_service.redis.Redis')
    def test_update_session_data(self, mock_redis):
        mock_client = Mock()
        existing_data = {
            "session_id": "test_session",
            "user_id": self.user_id,
            "username": "old_username"
        }
        
        mock_client.ping.return_value = True
        mock_client.get.return_value = json.dumps(existing_data)
        self.session_service.redis_client = mock_client
        
        updates = {"username": "new_username"}
        result = self.session_service.update_session_data("test_session", updates)
        
        self.assertTrue(result)
        # Verify setex was called with updated data
        call_args = mock_client.setex.call_args
        updated_data = json.loads(call_args[0][2])
        self.assertEqual(updated_data["username"], "new_username")


if __name__ == '__main__':
    unittest.main()