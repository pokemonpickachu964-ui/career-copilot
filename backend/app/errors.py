"""One error shape everywhere: {type, title, status, detail}."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("careercopilot.error")

TITLES = {
    400: "Bad request",
    401: "Unauthorized",
    403: "Forbidden",
    404: "Not found",
    405: "Method not allowed",
    409: "Conflict",
    413: "Payload too large",
    422: "Unprocessable content",
    429: "Too many requests",
    500: "Internal server error",
}


def error_body(status: int, detail: str, type_: str = "about:blank") -> dict:
    return {"type": type_, "title": TITLES.get(status, "Error"), "status": status, "detail": detail}


def install(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_handler(request: Request, exc: StarletteHTTPException):
        detail = exc.detail if isinstance(exc.detail, str) else "Request failed"
        return JSONResponse(status_code=exc.status_code,
                            content=error_body(exc.status_code, detail),
                            headers=getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        problems = []
        for err in exc.errors()[:4]:
            location = ".".join(str(part) for part in err.get("loc", ()) if part not in ("body", "query"))
            problems.append(f"{location or 'input'}: {err.get('msg', 'invalid')}")
        return JSONResponse(status_code=422,
                            content=error_body(422, "; ".join(problems) or "Invalid request"))

    @app.exception_handler(Exception)
    async def unhandled_handler(request: Request, exc: Exception):
        log.exception("unhandled_error", extra={"path": request.url.path, "method": request.method})
        return JSONResponse(status_code=500,
                            content=error_body(500, "Something went wrong on our side. Please try again."))
