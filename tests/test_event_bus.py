"""
Tests for StudioAI Pub/Sub Event Bus.
"""

from packages.application.event_bus import EventBus
from packages.domain.events import DomainEvent, FeatureCreatedEvent


def test_event_bus_publish_subscribe():
    bus = EventBus()
    bus.clear()
    events_received: list[DomainEvent] = []

    def on_feature_created(event: DomainEvent):
        events_received.append(event)

    bus.subscribe("FeatureCreated", on_feature_created)

    event = FeatureCreatedEvent(feature_id="f123", feature_name="PoliceAI")
    bus.publish(event)

    assert len(events_received) == 1
    assert events_received[0].event_type == "FeatureCreated"
