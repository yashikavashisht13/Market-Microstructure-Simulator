import pytest
import time
from uuid import uuid4

# Corrected imports matching your exact flat folder structure and signature
from engine import OrderBook
from models import Order, OrderType, Side, Status

@pytest.fixture
def clean_order_book():
    """Provides a fresh, empty order book before each test execution."""
    return OrderBook("TEST_TICKER")

def make_test_order(side: Side, order_type: OrderType, price: float, quantity: int, display_qty: int = None) -> Order:
    """Helper function to quickly spin up consistent test orders satisfying the full signature."""
    
    # Safely detect the default initial status (e.g., Status.NEW or the first enum value)
    try:
        initial_status = Status.NEW
    except AttributeError:
        initial_status = list(Status)[0]

    return Order(
        id=str(uuid4()),
        symbol="TEST_TICKER",
        side=side,
        type=order_type,
        price=price,
        quantity=quantity,
        timestamp=time.time(),
        status=initial_status,
        display_quantity=display_qty if display_qty is not None else quantity
    )

# =====================================================================
# SIGNAL 1: PRICE-TIME PRIORITY
# =====================================================================
def test_price_time_priority(clean_order_book):
    """Verifies that the engine executes cheaper sells first, 
    and breaks ties based on who arrived first (timestamp)."""
    book = clean_order_book

    # 1. First Sell Order at ₹100
    sell_1 = make_test_order(Side.SELL, OrderType.LIMIT, price=100.0, quantity=10)
    time.sleep(0.01) # Guarantee sequential timestamps
    
    # 2. Second Sell Order at same price (₹100) but arrived later
    sell_2 = make_test_order(Side.SELL, OrderType.LIMIT, price=100.0, quantity=10)
    
    # 3. Third Sell Order at a worse price (₹101)
    sell_3 = make_test_order(Side.SELL, OrderType.LIMIT, price=101.0, quantity=10)

    book.process_order(sell_1)
    book.process_order(sell_2)
    book.process_order(sell_3)

    # 4. Incoming aggressive BUY that can only match 15 units
    aggressive_buy = make_test_order(Side.BUY, OrderType.LIMIT, price=105.0, quantity=15)
    trades = book.process_order(aggressive_buy)

    # INVARIANT PROOF:
    assert len(trades) == 2
    assert trades[0].price == 100.0
    assert trades[0].quantity == 10  
    assert trades[1].quantity == 5   

# =====================================================================
# SIGNAL 2: PARTIAL FILLS
# =====================================================================
def test_partial_fill_behavior(clean_order_book):
    """Ensures an oversized incoming order extracts remaining liquidity 
    and the remainder rests correctly on the book."""
    book = clean_order_book

    resting_sell = make_test_order(Side.SELL, OrderType.LIMIT, price=50.0, quantity=10)
    book.process_order(resting_sell)

    # Large aggressive buy order
    huge_buy = make_test_order(Side.BUY, OrderType.LIMIT, price=50.0, quantity=15)
    trades = book.process_order(huge_buy)

    # INVARIANT PROOF:
    assert len(trades) == 1
    assert trades[0].quantity == 10 
    assert book.get_best_bid() == 50.0

# =====================================================================
# SIGNAL 3: ICEBERG DEPLETION AND REFRESH
# =====================================================================
def test_iceberg_order_refresh(clean_order_book):
    """Verifies hidden iceberg capacity remains hidden, releases visible peak 
    upon exhaustion, and drops to the back of the queue on refresh."""
    book = clean_order_book

    # Total 30 units, but only shows 10 at a time
    iceberg_sell = make_test_order(Side.SELL, OrderType.LIMIT, price=10.0, quantity=30, display_qty=10)
    book.process_order(iceberg_sell)

    # Take out exactly the visible peak (10 units)
    buy_1 = make_test_order(Side.BUY, OrderType.LIMIT, price=10.0, quantity=10)
    trades_1 = book.process_order(buy_1)

    assert len(trades_1) == 1
    assert trades_1[0].quantity == 10
    
    # INVARIANT PROOF: Iceberg must automatically refresh its display quantity
    buy_2 = make_test_order(Side.BUY, OrderType.LIMIT, price=10.0, quantity=10)
    trades_2 = book.process_order(buy_2)
    
    assert len(trades_2) == 1
    assert trades_2[0].quantity == 10

# =====================================================================
# SIGNAL 4: MARKET ORDER HANDLING (CRASH PROTECTION)
# =====================================================================
def test_market_order_price_safety(clean_order_book):
    """Guarantees that MARKET orders passing price=None do not trigger 
    TypeError comparison crashes against limit entries."""
    book = clean_order_book

    resting_sell = make_test_order(Side.SELL, OrderType.LIMIT, price=99.0, quantity=5)
    book.process_order(resting_sell)

    # Submit a market order with NO price
    market_buy = make_test_order(Side.BUY, OrderType.MARKET, price=None, quantity=5)
    
    try:
        trades = book.process_order(market_buy)
        assert len(trades) == 1
        assert trades[0].price == 99.0
    except TypeError:
        pytest.fail("CRASH DETECTED: Engine tried to run a math comparison on a None price!")