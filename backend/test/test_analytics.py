import pytest
from uuid import uuid4
from fastapi.testclient import TestClient
import datetime

from app.models.analytics import ViewingSession, ViewingEvent, ViewingEventType
from app.schemas.analytics import ViewingSessionCreate, ViewingEventCreate
from app.services.analytics_service import AnalyticsService


class TestAnalyticsService:
    def test_calculate_progress_percentage(self):
        """Тест вычисления процента просмотра"""
        assert AnalyticsService.calculate_progress_percentage(30, 100) == 30.0
        assert AnalyticsService.calculate_progress_percentage(50, 200) == 25.0
        assert AnalyticsService.calculate_progress_percentage(0, 100) == 0.0
        assert AnalyticsService.calculate_progress_percentage(100, 100) == 100.0
        assert AnalyticsService.calculate_progress_percentage(150, 100) == 100.0
        assert AnalyticsService.calculate_progress_percentage(10, 0) == 0.0
    
    def test_create_viewing_session(self, db, test_user, test_video):
        """Тест создания сессии просмотра"""
        session_data = ViewingSessionCreate(
            video_id=test_video.id,
            total_video_duration=120.0,
            device_type="desktop",
            browser="chrome",
            ip_address="127.0.0.1"
        )
        
        session = AnalyticsService.create_viewing_session(
            db=db,
            user_id=test_user.id,
            session_data=session_data
        )
        
        assert session is not None
        assert session.user_id == test_user.id
        assert session.video_id == test_video.id
        assert session.total_video_duration == 120.0
        assert session.device_type == "desktop"
        assert session.status == "active"
        assert session.progress_percentage == 0.0


class TestAnalyticsEndpoints:
    """Тесты HTTP эндпоинтов с реальной аутентификацией"""
    
    def test_start_session_with_auth(self, client: TestClient, auth_headers, test_video):
        """Тест создания сессии с авторизацией"""
        response = client.post(
            "/api/v1/analytics/sessions/start",
            json={
                "video_id": str(test_video.id),
                "total_video_duration": 120.0
            },
            headers=auth_headers
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["video_id"] == str(test_video.id)
        assert data["status"] == "active"
        assert data["progress_percentage"] == 0.0
    
    def test_track_event_requires_auth(self, client: TestClient, test_user, test_video, db):
        """Тест что без авторизации нельзя трекать события"""
        # Создаем сессию напрямую через сервис
        session_data = ViewingSessionCreate(
            video_id=test_video.id,
            total_video_duration=120.0
        )
        session = AnalyticsService.create_viewing_session(
            db=db,
            user_id=test_user.id,
            session_data=session_data
        )
        
        # Пытаемся отправить событие без токена
        response = client.post(
            "/api/v1/analytics/events",
            json={
                "session_id": str(session.id),
                "event_type": "play",
                "video_time": 0.0
            }
        )
        
        assert response.status_code == 401  # Unauthorized
    
    def test_track_event_with_auth(self, client: TestClient, auth_headers, test_video):
        """Тест трекинга события с авторизацией"""
        # Сначала создаем сессию
        start_response = client.post(
            "/api/v1/analytics/sessions/start",
            json={
                "video_id": str(test_video.id),
                "total_video_duration": 100.0
            },
            headers=auth_headers
        )
        assert start_response.status_code == 201
        session_id = start_response.json()["id"]
        
        # Трекаем событие
        response = client.post(
            "/api/v1/analytics/events",
            json={
                "session_id": session_id,
                "event_type": "play",
                "video_time": 0.0
            },
            headers=auth_headers
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["event_type"] == "play"
        assert data["video_time"] == 0.0
    
    def test_complete_viewing_flow(self, client: TestClient, auth_headers, test_video):
        """Полный поток просмотра"""
        # 1. Начинаем сессию
        start_response = client.post(
            "/api/v1/analytics/sessions/start",
            json={
                "video_id": str(test_video.id),
                "total_video_duration": 180.0
            },
            headers=auth_headers
        )
        assert start_response.status_code == 201
        session_id = start_response.json()["id"]
        
        # 2. Симулируем просмотр
        events = [
            {"event_type": "play", "video_time": 0.0},
            {"event_type": "pause", "video_time": 30.0},
            {"event_type": "seek", "video_time": 60.0, "event_data": {"from_time": 30, "to_time": 60}},
            {"event_type": "play", "video_time": 60.0},
            {"event_type": "complete", "video_time": 120.0},
        ]
        
        for event in events:
            event["session_id"] = session_id
            response = client.post("/api/v1/analytics/events", json=event, headers=auth_headers)
            assert response.status_code == 201
        
        # 3. Проверяем прогресс
        sessions_response = client.get("/api/v1/analytics/sessions", headers=auth_headers)
        assert sessions_response.status_code == 200
        sessions = sessions_response.json()
        
        # Находим нашу сессию
        session = next(s for s in sessions if s["id"] == session_id)
        
        assert session["progress_percentage"] == 100 # Потому что случилось событие complete
        assert session["status"] == "completed"
        assert session["max_watched_time"] == 120.0
    
    def test_get_sessions(self, client: TestClient, auth_headers, test_video):
        """Тест получения списка сессий"""
        # Создаем сессию
        response = client.post(
            "/api/v1/analytics/sessions/start",
            json={
                "video_id": str(test_video.id),
                "total_video_duration": 100.0
            },
            headers=auth_headers
        )
        assert response.status_code == 201
        
        # Получаем список сессий
        response = client.get("/api/v1/analytics/sessions", headers=auth_headers)
        
        assert response.status_code == 200
        sessions = response.json()
        assert len(sessions) > 0
        assert sessions[0]["video_id"] == str(test_video.id)
    
    def test_get_session_events(self, client: TestClient, auth_headers, test_video):
        """Тест получения событий сессии"""
        # Создаем сессию
        start_response = client.post(
            "/api/v1/analytics/sessions/start",
            json={
                "video_id": str(test_video.id),
                "total_video_duration": 100.0
            },
            headers=auth_headers
        )
        assert start_response.status_code == 201
        session_id = start_response.json()["id"]
        
        # Добавляем событие
        client.post(
            "/api/v1/analytics/events",
            json={
                "session_id": session_id,
                "event_type": "play",
                "video_time": 0.0
            },
            headers=auth_headers
        )
        
        # Получаем события
        response = client.get(
            f"/api/v1/analytics/sessions/{session_id}/events",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        events = response.json()
        assert len(events) == 1
        assert events[0]["event_type"] == "play"
    
    def test_access_other_users_session_denied(self, client: TestClient, auth_headers, db, test_video):
        """Тест что нельзя получить доступ к чужой сессии"""
        # Создаем другого пользователя и сессию для него
        from app.models.user import User, UserRole
        from app.core.security import get_password_hash
        
        other_user = User(
            id=uuid4(),
            first_name="Other",
            last_name="User",
            email="other@example.com",
            pass_hash=get_password_hash("password"),
            role=UserRole.user
        )
        db.add(other_user)
        db.commit()
        
        # Создаем сессию для другого пользователя
        session_data = ViewingSessionCreate(
            video_id=test_video.id,
            total_video_duration=100.0
        )
        other_session = AnalyticsService.create_viewing_session(
            db=db,
            user_id=other_user.id,
            session_data=session_data
        )
        
        # Пытаемся получить доступ к чужой сессии
        response = client.get(
            f"/api/v1/analytics/sessions/{other_session.id}/events",
            headers=auth_headers
        )
        
        # Должно быть 404 (сессия не найдена для текущего пользователя)
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


# Простые тесты без аутентификации для проверки базовой логики
def test_analytics_service_logic():
    """Тест логики сервиса без базы данных"""
    # Просто проверяем логику вычисления
    assert AnalyticsService.calculate_progress_percentage(50, 100) == 50.0
    assert AnalyticsService.calculate_progress_percentage(25, 50) == 50.0
    assert AnalyticsService.calculate_progress_percentage(0, 100) == 0.0