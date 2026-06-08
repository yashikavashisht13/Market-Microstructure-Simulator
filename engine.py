import heapq
import time
from models import Order, Side, OrderType, Trade, Status, replace

class OrderBook:
    def __init__(self, symbol: str):
        self.symbol = symbol
        self._bids = []         # Max-heap: (-price, timestamp, order_id)
        self._asks = []         # Min-heap: (price, timestamp, order_id)
        self._orders = {}       # Master storage map
        self._cancelled = set() 
        self.trade_history = [] 
        self.latency_history = [] 

    def cancel_order(self, order_id: str):
        if order_id in self._orders:
            self._cancelled.add(order_id)

    def _clean_bids(self):
        while self._bids and self._bids[0][2] in self._cancelled:
            _, _, order_id = heapq.heappop(self._bids)
            if order_id in self._orders: del self._orders[order_id]
            self._cancelled.remove(order_id)

    def _clean_asks(self):
        while self._asks and self._asks[0][2] in self._cancelled:
            _, _, order_id = heapq.heappop(self._asks)
            if order_id in self._orders: del self._orders[order_id]
            self._cancelled.remove(order_id)

    def get_best_bid(self) -> float | None:
        self._clean_bids()
        return -self._bids[0][0] if self._bids else None

    def get_best_ask(self) -> float | None:
        self._clean_asks()
        return self._asks[0][0] if self._asks else None

    def get_avg_latency(self) -> float:
        if not self.latency_history:
            return 0.0
        return round(sum(self.latency_history) / len(self.latency_history), 2)

    def process_order(self, incoming: Order) -> list[Trade]:
        start_ns = time.time_ns()
        self._orders[incoming.id] = incoming
        trades = []
        remaining_qty = incoming.quantity

        if incoming.side == Side.BUY:
            while remaining_qty > 0:
                self._clean_asks()
                if not self._asks:
                    break
                
                best_ask_price, _, ask_id = self._asks[0]
                resting_ask = self._orders[ask_id]

                if incoming.type == OrderType.LIMIT and incoming.price < best_ask_price:
                    break

                # Determine immediate match pool capacity for resting ask
                visible_ask_qty = resting_ask.display_quantity if resting_ask.display_quantity is not None else resting_ask.quantity
                visible_ask_qty = min(visible_ask_qty, resting_ask.quantity)

                fill_qty = min(remaining_qty, visible_ask_qty)
                trade = Trade(
                    trade_id=f"T_{time.time_ns()}",
                    buy_order_id=incoming.id,
                    sell_order_id=ask_id,
                    price=best_ask_price,
                    quantity=fill_qty,
                    timestamp=time.time()
                )
                trades.append(trade)
                self.trade_history.append(trade)
                remaining_qty -= fill_qty

                # Calculate modern structural states
                new_total_ask_qty = resting_ask.quantity - fill_qty
                
                if new_total_ask_qty == 0:
                    self._orders[ask_id] = replace(resting_ask, quantity=0, status=Status.FILLED)
                    heapq.heappop(self._asks)
                else:
                    if resting_ask.display_quantity is not None:
                        new_display = resting_ask.display_quantity - fill_qty
                        if new_display == 0:
                            # Iceberg tip is cleared! Refresh display cap and lose time-priority position
                            refreshed_display = min(new_total_ask_qty, resting_ask.display_quantity)
                            self._orders[ask_id] = replace(
                                resting_ask, 
                                quantity=new_total_ask_qty, 
                                display_quantity=refreshed_display,
                                timestamp=time.time(), # New timestamp pushes it back in time-priority
                                status=Status.PARTIALLY_FILLED
                            )
                            heapq.heappop(self._asks)
                            heapq.heappush(self._asks, (best_ask_price, time.time(), ask_id))
                        else:
                            # Partially filled visible segment remains intact
                            self._orders[ask_id] = replace(resting_ask, quantity=new_total_ask_qty, display_quantity=new_display, status=Status.PARTIALLY_FILLED)
                    else:
                        self._orders[ask_id] = replace(resting_ask, quantity=new_total_ask_qty, status=Status.PARTIALLY_FILLED)

            if remaining_qty > 0:
                status = Status.PARTIALLY_FILLED if remaining_qty < incoming.quantity else Status.PENDING
                updated_incoming = replace(incoming, quantity=remaining_qty, status=status)
                self._orders[incoming.id] = updated_incoming
                heapq.heappush(self._bids, (-incoming.price, incoming.timestamp, incoming.id))
            else:
                self._orders[incoming.id] = replace(incoming, quantity=0, status=Status.FILLED)

        else: # Incoming SELL Execution Loop
            while remaining_qty > 0:
                self._clean_bids()
                if not self._bids:
                    break
                
                neg_bid_price, _, buy_id = self._bids[0]
                best_bid_price = -neg_bid_price
                resting_buy = self._orders[buy_id]

                if incoming.type == OrderType.LIMIT and incoming.price > best_bid_price:
                    break

                visible_buy_qty = resting_buy.display_quantity if resting_buy.display_quantity is not None else resting_buy.quantity
                visible_buy_qty = min(visible_buy_qty, resting_buy.quantity)

                fill_qty = min(remaining_qty, visible_buy_qty)
                trade = Trade(
                    trade_id=f"T_{time.time_ns()}",
                    buy_order_id=buy_id,
                    sell_order_id=incoming.id,
                    price=best_bid_price,
                    quantity=fill_qty,
                    timestamp=time.time()
                )
                trades.append(trade)
                self.trade_history.append(trade)
                remaining_qty -= fill_qty

                new_total_buy_qty = resting_buy.quantity - fill_qty
                
                if new_total_buy_qty == 0:
                    self._orders[buy_id] = replace(resting_buy, quantity=0, status=Status.FILLED)
                    heapq.heappop(self._bids)
                else:
                    if resting_buy.display_quantity is not None:
                        new_display = resting_buy.display_quantity - fill_qty
                        if new_display == 0:
                            # Iceberg peak depleted! Force replenishment strategy sequence
                            refreshed_display = min(new_total_buy_qty, resting_buy.display_quantity)
                            self._orders[buy_id] = replace(
                                resting_buy, 
                                quantity=new_total_buy_qty, 
                                display_quantity=refreshed_display,
                                timestamp=time.time(),
                                status=Status.PARTIALLY_FILLED
                            )
                            heapq.heappop(self._bids)
                            heapq.heappush(self._bids, (-best_bid_price, time.time(), buy_id))
                        else:
                            self._orders[buy_id] = replace(resting_buy, quantity=new_total_buy_qty, display_quantity=new_display, status=Status.PARTIALLY_FILLED)
                    else:
                        self._orders[buy_id] = replace(resting_buy, quantity=new_total_buy_qty, status=Status.PARTIALLY_FILLED)

            if remaining_qty > 0:
                status = Status.PARTIALLY_FILLED if remaining_qty < incoming.quantity else Status.PENDING
                updated_incoming = replace(incoming, quantity=remaining_qty, status=status)
                self._orders[incoming.id] = updated_incoming
                heapq.heappush(self._asks, (incoming.price, incoming.timestamp, incoming.id))
            else:
                self._orders[incoming.id] = replace(incoming, quantity=0, status=Status.FILLED)

        duration_μs = (time.time_ns() - start_ns) / 1000.0
        self.latency_history.append(duration_μs)
        if len(self.latency_history) > 100:
            self.latency_history.pop(0)

        return trades
    
    def get_spread(self) -> float | None:
        best_bid = self.get_best_bid()
        best_ask = self.get_best_ask()
        if best_bid is not None and best_ask is not None:
            return round(best_ask - best_bid, 2)
        return None

    def get_bids_depth(self, depth=5) -> list[dict]:
        price_map = {}
        for neg_price, _, order_id in self._bids:
            if order_id in self._cancelled: continue
            order = self._orders.get(order_id)
            if order and order.quantity > 0:
                price = -neg_price
                visible_qty = order.display_quantity if order.display_quantity is not None else order.quantity
                visible_qty = min(visible_qty, order.quantity)
                price_map[price] = price_map.get(price, 0) + visible_qty
        return sorted([{"price": p, "quantity": q} for p, q in price_map.items()], key=lambda x: x["price"], reverse=True)[:depth]

    def get_asks_depth(self, depth=5) -> list[dict]:
        price_map = {}
        for price, _, order_id in self._asks:
            if order_id in self._cancelled: continue
            order = self._orders.get(order_id)
            if order and order.quantity > 0:
                visible_qty = order.display_quantity if order.display_quantity is not None else order.quantity
                visible_qty = min(visible_qty, order.quantity)
                price_map[price] = price_map.get(price, 0) + visible_qty
        return sorted([{"price": p, "quantity": q} for p, q in price_map.items()], key=lambda x: x["price"])[:depth]