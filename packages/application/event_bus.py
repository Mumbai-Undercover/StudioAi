"""
StudioAI Pub/Sub Event Bus Infrastructure.
"""

from collections import defaultdict
from collections.abc import Callable

from loguru import logger

from packages.domain.events import DomainEvent

EventHandler = Callable[[DomainEvent], None]


class EventBus:
    """Decoupled in-memory Event Bus for domain event publishing and subscription."""

    _instance: "EventBus | None" = None

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)

    @classmethod
    def get_instance(cls) -> "EventBus":
        if cls._instance is None:
            cls._instance = EventBus()
        return cls._instance

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        """Register a handler callback for an event type."""
        self._handlers[event_type].append(handler)
        logger.debug(f"Subscribed handler {handler.__name__} to event {event_type}")

    def publish(self, event: DomainEvent) -> None:
        """Publish an event to all subscribed handlers."""
        event_type = event.event_type
        handlers = self._handlers.get(event_type, [])
        logger.info(
            f"Publishing event [{event_type}] from {event.source} ({len(handlers)} handlers)"
        )

        for handler in handlers:
            try:
                handler(event)
            except Exception as e:
                logger.error(
                    f"Error executing handler {handler.__name__} for event {event_type}: {e}"
                )

    def clear(self) -> None:
        """Clear all registered handlers."""
        self._handlers.clear()
