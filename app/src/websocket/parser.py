from __future__ import annotations

from pydantic import TypeAdapter, ValidationError

from app.src.schemas.websocket import ClientMessage

_client_message_adapter = TypeAdapter(ClientMessage)


class InvalidWebSocketMessageError(ValueError):
    pass


def parse_client_message(
    payload: str,
) -> ClientMessage:
    try:
        return _client_message_adapter.validate_json(payload)

    except ValidationError as exc:
        raise InvalidWebSocketMessageError("Invalid WebSocket message.") from exc
