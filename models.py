from dataclasses import dataclass
from enum import Enum

class Side(Enum):
    BUY = "BUY"
    SELL = "SELL"

class OrderType(Enum):
    LIMIT = "LIMIT"
    MARKET = "MARKET"

class Status(Enum):
    PENDING = "PENDING"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"

@dataclass(frozen=True)
class Order:
    id: str
    symbol: str
    side: Side
    type: OrderType
    price: float
    quantity: int
    timestamp: float
    status: Status
    display_quantity: int = None  # None means regular order; integer means Iceberg

@dataclass(frozen=True)
class Trade:
    trade_id: str
    buy_order_id: str
    sell_order_id: str
    price: float
    quantity: int
    timestamp: float

def replace(obj, **changes):
    from dataclasses import replace as dc_replace
    return dc_replace(obj, **changes)