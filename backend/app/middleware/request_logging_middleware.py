import logging
import time
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Логирует вызовы всех обработчиков:
    - INFO: старт и завершение запроса
    - DEBUG: дополнительные детали (client, handler)
    """

    def __init__(self, app):
        super().__init__(app)
        self.logger = logging.getLogger("app.request")

    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()
        handler_name = self._get_handler_name(request)

        self.logger.info(
            "START %s %s handler=%s", request.method, request.url.path, handler_name
        )
        self.logger.debug(
            "DETAIL method=%s path=%s client=%s handler=%s",
            request.method,
            request.url.path,
            request.client,
            handler_name,
        )

        try:
            response = await call_next(request)
        except Exception as exc:  # noqa: BLE001
            self.logger.error(
                "ERROR %s %s handler=%s exc=%s",
                request.method,
                request.url.path,
                handler_name,
                exc,
                exc_info=True,
            )
            raise

        elapsed_ms = (time.perf_counter() - start) * 1000
        self.logger.info(
            "END %s %s status=%s handler=%s duration=%.2fms",
            request.method,
            request.url.path,
            response.status_code,
            handler_name,
            elapsed_ms,
        )
        return response

    @staticmethod
    def _get_handler_name(request: Request) -> str:
        endpoint = request.scope.get("endpoint")
        if endpoint:
            return getattr(endpoint, "__name__", endpoint.__class__.__name__)
        return "unknown_handler"
