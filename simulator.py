import time
import random
import httpx

API_URL = "http://localhost:8000/orders"

def generate_mock_order(order_id: int):
    side = random.choice(["BUY", "SELL"])
    order_type = "LIMIT"
    
    base_price = 150.00
    price_offset = round(random.uniform(-3.0, 3.0), 2)
    price = round(base_price + price_offset, 2)
    
    # 25% chance to create a massive institutional Iceberg order block
    if random.random() < 0.25:
        quantity = random.randint(400, 800)        # Large hidden volume block
        display_quantity = random.randint(15, 35)   # Tiny visible public slice
        return {
            "id": f"ICEBERG_{order_id}_{int(time.time_ns())}",
            "side": side,
            "order_type": order_type,
            "price": price,
            "quantity": quantity,
            "display_quantity": display_quantity
        }
    else:
        quantity = random.randint(5, 60)
        return {
            "id": f"ORD_{order_id}_{int(time.time_ns())}",
            "side": side,
            "order_type": order_type,
            "price": price,
            "quantity": quantity,
            "display_quantity": None
        }

def run_simulation():
    print("Launching Microstructure Simulation Loop with Iceberg Order primitives...")
    client = httpx.Client()
    order_id = 1
    
    while True:
        try:
            payload = generate_mock_order(order_id)
            resp = client.post(API_URL, json=payload, timeout=2.0)
            
            if resp.status_code == 200:
                data = resp.json()
                if "ICEBERG" in payload["id"]:
                    print(f"Posted Iceberg Order {payload['id']} | Total Qty: {payload['quantity']} (Visible: {payload['display_quantity']}) @ Price: ₹{payload['price']}")
                else:
                    print(f"Posted Order {payload['id']} | Qty: {payload['quantity']} @ Price: ₹{payload['price']} | Generated Fills: {data.get('trades_generated')}")
            
            order_id += 1
            time.sleep(random.uniform(0.3, 0.8)) # Rapid streaming bursts
            
        except Exception as e:
            print(f"Network synchronization latency error: {e}")
            time.sleep(2)

if __name__ == "__main__":
    run_simulation()