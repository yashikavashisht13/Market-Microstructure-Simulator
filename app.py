import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import time
import webbrowser
from contextlib import asynccontextmanager

from models import Order, Side, OrderType, Status
from engine import OrderBook
from events import EventBus, BookUpdated, TradeExecuted, OrderPlaced

SYMBOL = "AAPL"
order_book = OrderBook(SYMBOL)
event_bus = EventBus()

# --- MODERN LIFESPAN LIFECYCLE (AUTO-LAUNCH BROWSER) ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Executes tasks instantly as the ASGI server wraps up port initialization.
    Safely spins out an independent background thread to trigger the system browser.
    """
    def open_browser():
        time.sleep(1.5)  # Buffer pause ensuring local network interfaces are fully active
        print("\n🚀 Launching Real-Time Market Dashboard at http://localhost:3000 ...\n")
        webbrowser.open("http://localhost:3000")
    
    # Schedule execution onto a side-worker thread, leaving the main ASGI app completely non-blocked
    asyncio.create_task(asyncio.to_thread(open_browser))
    yield

# Initialize FastAPI app binding the new lifespan manager directly
app = FastAPI(title="Market Microstructure Simulator API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class OrderRequest(BaseModel):
    id: str
    side: str
    order_type: str
    price: float | None = None
    quantity: int
    display_quantity: int | None = None

async def broadcast_book_update():
    best_bid = order_book.get_best_bid()
    best_ask = order_book.get_best_ask()
    spread = order_book.get_spread()
    avg_latency = order_book.get_avg_latency()
    
    bids_depth = order_book.get_bids_depth(depth=5)
    asks_depth = order_book.get_asks_depth(depth=5)
    
    sanitized_bids = [{"price": float(b["price"]), "quantity": int(b["quantity"])} for b in bids_depth]
    sanitized_asks = [{"price": float(a["price"]), "quantity": int(a["quantity"])} for a in asks_depth]

    await event_bus.publish(
        BookUpdated(
            symbol=SYMBOL,
            best_bid=float(best_bid) if best_bid else None,
            best_ask=float(best_ask) if best_ask else None,
            spread=float(spread) if spread else None,
            bids_depth=sanitized_bids,
            asks_depth=sanitized_asks,
            avg_latency=avg_latency
        )
    )

@app.post("/orders")
async def place_order(req: OrderRequest):
    side_enum = Side.BUY if req.side.upper() == "BUY" else Side.SELL
    type_enum = OrderType.LIMIT if req.order_type.upper() == "LIMIT" else OrderType.MARKET

    incoming_order = Order(
        id=req.id,
        symbol=SYMBOL,
        side=side_enum,
        type=type_enum,
        price=req.price,
        quantity=req.quantity,
        timestamp=time.time(),
        status=Status.PENDING,
        display_quantity=req.display_quantity
    )

    await event_bus.publish(OrderPlaced(incoming_order))
    trades = order_book.process_order(incoming_order)

    for trade in trades:
        await event_bus.publish(TradeExecuted(trade))

    await broadcast_book_update()
    return {"status": "processed", "trades_generated": len(trades)}

@app.delete("/orders/{order_id}")
async def cancel_order(order_id: str):
    order_book.cancel_order(order_id)
    await broadcast_book_update()
    return {"status": "cancelled", "id": order_id}

@app.get("/book")
def get_order_book():
    return {
        "symbol": SYMBOL,
        "best_bid": order_book.get_best_bid(),
        "best_ask": order_book.get_best_ask(),
        "spread": order_book.get_spread()
    }

@app.websocket("/ws")
async def market_data_feed(websocket: WebSocket):
    await websocket.accept()
    
    queue = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def on_book_update(event: BookUpdated):
        loop.call_soon_threadsafe(
            lambda: asyncio.create_task(
                queue.put({
                    "type": "BOOK_UPDATE",
                    "best_bid": event.best_bid,
                    "best_ask": event.best_ask,
                    "spread": event.spread,
                    "bids_depth": event.bids_depth,
                    "asks_depth": event.asks_depth,
                    "avg_latency": event.avg_latency
                })
            )
        )

    def on_trade_execute(event: TradeExecuted):
        loop.call_soon_threadsafe(
            lambda: asyncio.create_task(
                queue.put({
                    "type": "TRADE",
                    "price": float(event.trade.price),
                    "quantity": int(event.trade.quantity),
                    "timestamp": float(event.trade.timestamp)
                })
            )
        )

    event_bus.subscribe(BookUpdated, on_book_update)
    event_bus.subscribe(TradeExecuted, on_trade_execute)

    async def send_loop():
        try:
            while True:
                data = await queue.get()
                await websocket.send_json(data)
                queue.task_done()
        except Exception:
            pass

    async def receive_loop():
        try:
            while True:
                await websocket.receive_text()
        except WebSocketDisconnect:
            pass

    writer_task = asyncio.create_task(send_loop())
    reader_task = asyncio.create_task(receive_loop())

    try:
        await asyncio.wait([writer_task, reader_task], return_when=asyncio.FIRST_COMPLETED)
    finally:
        writer_task.cancel()
        reader_task.cancel()