import json
import logging
from datetime import datetime, timezone

from fastapi import Request

access_logger = logging.getLogger("helpdesk.access")
access_logger.setLevel(logging.INFO)
access_logger.propagate = False
access_logger.addHandler(logging.StreamHandler())
ticket_logger = logging.getLogger("helpdesk.ticket_events")
ticket_logger.setLevel(logging.INFO)
ticket_logger.propagate = False
ticket_logger.addHandler(logging.FileHandler("ticket-events.jsonl", delay=True, encoding="utf-8"))

KNOWN_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}


def log_event(logger: logging.Logger, event: str, **fields) -> None:
    entry = {
        "time": datetime.now(timezone.utc).isoformat(),
        "event": event,
        **fields,
    }
    logger.info(json.dumps(entry, separators=(",", ":")))


async def log_request(request: Request, call_next):
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        route = request.scope.get("route")
        log_event(
            access_logger,
            "http_request",
            method=request.method if request.method in KNOWN_METHODS else "OTHER",
            route=getattr(route, "path", "<unmatched>"),
            status=status_code,
            user_id=getattr(request.state, "user_id", None),
        )


def write_ticket_created(ticket_id: int) -> None:
    log_event(ticket_logger, "ticket_created", ticket_id=ticket_id)
