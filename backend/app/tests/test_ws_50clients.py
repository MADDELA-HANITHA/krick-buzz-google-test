import asyncio
import json
import os
import socket
import statistics
import threading
import time

import uvicorn
import websockets

os.environ["DATABASE_URL"] = "sqlite:///./test_ws_load.db"
os.environ["SIMULATOR_AUTO_START"] = "false"

from app.database.session import Base, SessionLocal, engine
from app.simulator.engine import simulator
from main import app


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def run_verification():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        simulator.ensure_demo_match(db, "demo")
    finally:
        db.close()

    port = find_free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Wait for server to be ready
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                break
        except OSError:
            await asyncio.sleep(0.1)

    ws_base = f"ws://127.0.0.1:{port}/ws?matchId=demo"

    try:
        # 1. Three separate simultaneous sessions
        c1 = await websockets.connect(f"{ws_base}&since=0", proxy=None)
        c2 = await websockets.connect(f"{ws_base}&since=0", proxy=None)
        c3 = await websockets.connect(f"{ws_base}&since=0", proxy=None)

        await simulator.generate_next_ball("demo")
        await simulator.generate_next_ball("demo")

        seqs = []
        for idx, ws in enumerate([c1, c2, c3], start=1):
            b1 = json.loads(await asyncio.wait_for(ws.recv(), timeout=2.0))
            b2 = json.loads(await asyncio.wait_for(ws.recv(), timeout=2.0))
            assert (b1["seq"], b2["seq"]) == (1, 2), f"Client {idx} got wrong seqs: {b1['seq']}, {b2['seq']}"
            seqs.append((b1["seq"], b2["seq"]))
        print(f"[PASS] 3 simultaneous sessions received identical balls: {seqs}")

        # 2. Disconnect client 3, generate 3 missed balls, reconnect with since=2
        await c3.close()
        await simulator.generate_next_ball("demo")
        await simulator.generate_next_ball("demo")
        await simulator.generate_next_ball("demo")

        # Clients 1 and 2 receive live balls 3, 4, 5
        for ws in [c1, c2]:
            live_seqs = [json.loads(await asyncio.wait_for(ws.recv(), timeout=2.0))["seq"] for _ in range(3)]
            assert live_seqs == [3, 4, 5]

        # Reconnect client 3 with since=2
        c3_re = await websockets.connect(f"{ws_base}&since=2", proxy=None)
        replayed = [json.loads(await asyncio.wait_for(c3_re.recv(), timeout=2.0))["seq"] for _ in range(3)]
        assert replayed == [3, 4, 5], f"Expected [3,4,5], got {replayed}"
        print(f"[PASS] Reconnected client received all missed balls in order (no dupes/skips): {replayed}")

        await c1.close()
        await c2.close()
        await c3_re.close()

        # 3. 50-client concurrent WebSocket broadcast latency test
        num_clients = 50
        clients = await asyncio.gather(*[websockets.connect(f"{ws_base}&since=5", proxy=None) for _ in range(num_clients)])

        t0 = time.perf_counter()
        sent_ball = await simulator.generate_next_ball("demo")
        assert sent_ball["seq"] == 6

        async def recv_one(ws):
            raw = await asyncio.wait_for(ws.recv(), timeout=2.0)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            msg = json.loads(raw)
            assert msg["seq"] == 6
            return elapsed_ms

        latencies = await asyncio.gather(*[recv_one(ws) for ws in clients])
        await asyncio.gather(*[ws.close() for ws in clients])

        latencies_sorted = sorted(latencies)
        min_ms = min(latencies)
        avg_ms = statistics.mean(latencies)
        p95_ms = latencies_sorted[int(0.95 * (len(latencies_sorted) - 1))]
        max_ms = max(latencies)

        print(
            f"[PASS] 50-client broadcast delivered seq=6 to {len(latencies)}/{num_clients} clients | "
            f"min={min_ms:.2f}ms avg={avg_ms:.2f}ms p95={p95_ms:.2f}ms max={max_ms:.2f}ms"
        )
        assert max_ms < 1000.0, f"Max latency {max_ms:.2f}ms exceeded 1000ms target"
    finally:
        server.should_exit = True
        thread.join(timeout=3)


if __name__ == "__main__":
    asyncio.run(run_verification())
