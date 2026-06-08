from dataclasses import dataclass, field
from models import Order, Trade

class Event:
    pass

@dataclass
class OrderPlaced(Event):
    order: Order

@dataclass
class TradeExecuted(Event):
    trade: Trade

@dataclass
class BookUpdated(Event):
    symbol: str
    best_bid: float | None
    best_ask: float | None
    spread: float | None
    bids_depth: list[dict] = field(default_factory=list)
    asks_depth: list[dict] = field(default_factory=list)
    avg_latency: float = 0.0

class EventBus:
    def __init__(self):
        self._listeners = {}

    def subscribe(self, event_type: type, listener):
        if event_type not in self._listeners:
            self._listeners[event_type] = []
        self._listeners[event_type].append(listener)

    async def publish(self, event: Event):
        event_type = type(event)
        if event_type in self._listeners:
            for listener in self._listeners[event_type]:
                listener(event)