# Limit Order Book & Market Microstructure Simulator

A deterministic, single-threaded, in-memory limit order book (LOB) and matching engine simulator built to model core financial market mechanics. The system is designed for correctness and reproducibility of market microstructure behavior rather than production-grade performance optimization, isolating execution logic from network boundaries and separating asynchronous order ingress from market data streaming.

> **Note:** This is a single-node, in-memory simulation of an exchange architecture, designed for deterministic execution behavior and educational clarity.

---

##  System Design & Boundaries

The architecture enforces a strict separation of concerns, ensuring the matching engine remains isolated from network I/O timing and async execution overhead.

```text
+-----------------------------------------------------------------------+
|                         LIQUIDITY GENERATOR                           |
|                            (simulator.py)                             |
+-----------------------------------------------------------------------+
                                   |
                         [ HTTP POST /orders ]  (Order Ingress)
                                   v
+-----------------------------------------------------------------------+
|                         GATEWAY API LAYER                             |
|                             (app.py)                                  |
+-----------------------------------------------------------------------+
                                   |
                  [ In-Memory Direct Function Call ]
                                   v
+-----------------------------------------------------------------------+
|                     DETERMINISTIC MATCHING ENGINE                     |
|                            (engine.py)                                |
|                                                                       |
|      +-------------------------+     +-------------------------+      |
|      |    BUY QUEUE (Max-Heap) |     |   SELL QUEUE (Min-Heap) |      |
|      +-------------------------+     +-------------------------+      |
|                                   |                                   |
|                      [ Price-Time Matching Loop ]                     |
+-----------------------------------------------------------------------+
                                   |
                      [ Propagates Execution Events ]
                                   v
+-----------------------------------------------------------------------+
|                        IN-PROCESS EVENT BUS                           |
|                            (events.py)                                |
+-----------------------------------------------------------------------+
                                   |
         +-------------------------+-------------------------+
         |                                                   |
         v                                                   v
[ Execution/Risk Listeners ]                    [ Market Data Publisher ]
(Internal Logging/Invariants)                                |
                                                  (Async Callback)
                                                             v
                                                +-----------------------+
                                                |   WEBSOCKET STREAM    |
                                                +-----------------------+
                                                             |
                                                  (Real-Time Delta Push)
                                                             v
                                                +-----------------------+
                                                |     DASHBOARD UI      |
                                                +-----------------------+
