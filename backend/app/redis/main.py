from session_service import SessionService
from config import RedisConfig

def main():
    # Initialize session service
    config = RedisConfig()
    session_service = SessionService(
        host=config.host,
        port=config.port,
        password=config.password,
        db=config.db,
        session_ttl=config.session_ttl
    )
    
    # Example usage
    user_id = "user123"
    session_data = {
        "username": "john_doe",
        "email": "john@example.com",
        "role": "admin"
    }
    
    # Create session
    session_id = session_service.create_session(user_id, session_data)
    print(f"Created session: {session_id}")
    
    # Get session
    session = session_service.get_session(session_id)
    print(f"Session data: {session}")
    
    # Get active sessions count
    count = session_service.get_active_sessions_count(user_id)
    print(f"Active sessions: {count}")
    
    # Update session
    session_service.update_session_data(session_id, {"last_action": "login"})
    
    # Terminate session
    session_service.terminate_session(session_id)

if __name__ == "__main__":
    main()