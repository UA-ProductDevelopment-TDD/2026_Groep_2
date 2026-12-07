"""
Marshall (Bittle X Add-on) Main Bridge Server.

Responsibilities:
1. Accept a live camera video stream + MLX90614 thermal readings over WiFi:
   - Push mode: WebSocket `/ws/camera` or HTTP `POST /api/camera/frame`
   - Pull mode: Pulls MJPEG stream from `CAMERA_STREAM_URL` (or `http://<CAMERA_IP>:81/stream`)
2. Serve the Web + WebXR (VR) application at `/`
3. Broadcast the video stream to browsers & VR headsets via:
   - `GET /stream` (multipart MJPEG stream per `docs/interfaces.md`)
   - `GET /frame.jpg` (low-latency single JPEG for WebGL textures)
   - `WS /ws` (JSON telemetry & control per `docs/interfaces.md`, plus optional binary frame push for VR)
"""

import argparse
import asyncio
import contextlib
import json
import math
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

import cv2
import httpx
import numpy as np
import uvicorn
from bittle_driver import BittleDriver, DriveMapping
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    Response,
    StreamingResponse,
)
from fastapi.staticfiles import StaticFiles

STATIC_DIR = Path(__file__).parent / "static"
UI_ASSETS_DIR = Path(__file__).resolve().parents[2] / "ui-ux" / "marshall-ui-svg"
MAX_CAMERA_FRAME_BYTES = 1024 * 1024
STUDIO_ORIGINS = ("http://127.0.0.1:8765", "http://localhost:8765")
PUMP_PIN = 25
TANK_EMPTY_SECONDS = 30.0  # Full water tank empties in 30 seconds of spraying
SPRAY_BURST_SECONDS = 3.0  # Duration of one extinguish spray burst (<= 5s firmware safety cutoff)


class StreamState:
    def __init__(self, studio_mode: bool = False) -> None:
        message = "Waiting for Bittle Studio's Perspective view..." if studio_mode else "Waiting for WiFi camera stream..."
        self.placeholder_jpeg = self._make_placeholder_frame(message)
        self.latest_jpeg = self.placeholder_jpeg
        self.last_frame_time: float = 0.0
        self.frame_seq: int = 0
        self.fps: float = 0.0
        self._fps_counter: int = 0
        self._fps_window_start: float = time.monotonic()
        self.frame_event = asyncio.Event()

        # Thermal sensor state (MLX90614)
        self.temperature: float = 22.5
        self.ambient: float = 22.5
        self.fire_level: int = 0
        self.fire_detected: bool = False
        # A real MLX90614 (POST /api/sensor) always wins over the camera simulator's fake readings
        self.last_live_sensor_time: float = 0.0
        self.last_sim_sensor_time: float = 0.0

        # Robot status (simulated until BiBoard WebSocket is connected)
        self.battery_voltage: float = 7.6
        self.water_level_float: float = 100.0
        self.water_percent: int = 100
        self.pump_on: bool = False
        self.biboard_connected: bool = False
        self.last_drive = {"x": 0.0, "y": 0.0}
        self.extinguish_task: asyncio.Task | None = None
        self.spray_task: asyncio.Task | None = None

        # Connected browser / VR clients on /ws
        self.clients: set[WebSocket] = set()
    @property
    def camera_connected(self) -> bool:
        return self.last_frame_time > 0 and (time.monotonic() - self.last_frame_time) < 3.0

    def update_frame(self, jpeg_bytes: bytes) -> None:
        if not jpeg_bytes:
            return
        now = time.monotonic()
        self.last_frame_time = now
        self._fps_counter += 1
        elapsed = now - self._fps_window_start
        if elapsed >= 1.0:
            self.fps = round(self._fps_counter / elapsed, 1)
            self._fps_counter = 0
            self._fps_window_start = now
        self.publish_frame(jpeg_bytes)

    def publish_frame(self, jpeg_bytes: bytes) -> None:
        self.latest_jpeg = jpeg_bytes
        self.frame_seq += 1
        self.frame_event.set()
        self.frame_event = asyncio.Event()

    @property
    def sensor_source(self) -> str:
        """'sensor' = real MLX90614, 'sim' = camera simulator, 'none' = no readings yet."""
        now = time.monotonic()
        if now - self.last_live_sensor_time < 3.0:
            return "sensor"
        if now - self.last_sim_sensor_time < 3.0:
            return "sim"
        return "none"

    def update_thermal(self, temperature: float, ambient: float, live: bool = False) -> None:
        now = time.monotonic()
        if live:
            self.last_live_sensor_time = now
        else:
            self.last_sim_sensor_time = now
            if now - self.last_live_sensor_time < 3.0:
                return  # real sensor is active: ignore simulated values
        self.temperature = round(float(temperature), 2)
        self.ambient = round(float(ambient), 2)
        # Compute fire meter level (0-100) from (temperature - ambient) per docs/interfaces.md
        delta = max(0.0, self.temperature - self.ambient)
        # Full scale (~100) at +35C above ambient (tea-light candle at close range)
        # TODO: provisional values (35 C full scale, threshold 45); calibrate with a real tea light.
        self.fire_level = int(min(100, round((delta / 35.0) * 100)))
        self.fire_detected = self.fire_level >= 45

    @staticmethod
    def _make_placeholder_frame(message: str) -> bytes:
        img = np.zeros((480, 640, 3), dtype=np.uint8)
        img[:] = (28, 24, 22)
        cv2.putText(
            img,
            "MARSHALL SERVER - CAMERA OFFLINE",
            (95, 210),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            (90, 180, 255),
            2,
            cv2.LINE_AA,
        )
        cv2.putText(
            img,
            message,
            (115, 255),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (200, 200, 200),
            1,
            cv2.LINE_AA,
        )
        ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        return buf.tobytes() if ok else b""


def on_gait_changed(mapping: DriveMapping) -> None:
    asyncio.create_task(
        broadcast_json(
            {
                "type": "robot_gait",
                "gait": mapping.command,
                "name": mapping.name,
                "turbo": mapping.turbo,
            }
        )
    )


driver = BittleDriver(on_gait_change=on_gait_changed)
state = StreamState(studio_mode=driver.studio_mode)
DRIVE_TIMEOUT = 0.5
ALLOWED_ACTIONS = {"ksit", "kup", "kpee", "khi", "kbalance", "toggle_sit"}
control_lock = asyncio.Lock()
control_client: WebSocket | None = None
drive_deadline: float | None = None


async def stop_control() -> None:
    """Clear active control and stop the robot while holding control_lock."""
    global control_client, drive_deadline
    control_client = None
    drive_deadline = None
    state.last_drive = {"x": 0.0, "y": 0.0, "turbo": False}
    task = state.extinguish_task
    if task is not None and not task.done():
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
        asyncio.create_task(broadcast_json({"type": "extinguish_state", "state": "failed"}))
    await driver.emergency_stop()


async def drive_watchdog() -> None:
    while True:
        await asyncio.sleep(0.05)
        async with control_lock:
            if drive_deadline is not None and time.monotonic() >= drive_deadline:
                await stop_control()


async def broadcast_json(payload: dict) -> None:
    if not state.clients:
        return
    data = json.dumps(payload)
    stale: list[WebSocket] = []
    for ws in list(state.clients):
        try:
            await ws.send_text(data)
        except (WebSocketDisconnect, RuntimeError, ConnectionResetError, OSError):
            stale.append(ws)
    for ws in stale:
        state.clients.discard(ws)


async def send_subscribed_frames(ws: WebSocket) -> None:
    """Let each viewer send at its own pace, skipping frames it missed."""
    last_sent_seq = -1
    try:
        while True:
            if state.frame_seq == last_sent_seq:
                await state.frame_event.wait()
            last_sent_seq = state.frame_seq
            await ws.send_bytes(state.latest_jpeg)
    except (WebSocketDisconnect, RuntimeError, OSError):
        return


def robot_status() -> dict:
    connected = driver.is_connected
    return {
        "type": "status",
        "battery": state.battery_voltage,
        "water": state.water_percent,
        "fps": state.fps if state.camera_connected else 0.0,
        "gait": driver.current_gait,
        "gait_name": driver.current_gait_name,
        "control_target": "studio" if driver.studio_mode else "bittle",
        "connected": {
            "biboard": connected and not driver.studio_mode,
            "camera": state.camera_connected,
            "robot": connected,
        },
    }


async def telemetry_loop() -> None:
    """Broadcast `status` (1 Hz) and `fire` (4 Hz) messages per `docs/interfaces.md`."""
    tick = 0
    while True:
        await asyncio.sleep(0.25)
        tick += 1
        if driver.studio_mode and not state.camera_connected and state.latest_jpeg is not state.placeholder_jpeg:
            state.publish_frame(state.placeholder_jpeg)

        # Fire message (4 times per second, docs/interfaces.md requires >= 2 Hz)
        await broadcast_json(
            {
                "type": "fire",
                "detected": state.fire_detected,
                "level": state.fire_level,
                "temperature": state.temperature,
                "ambient": state.ambient,
                "source": state.sensor_source,
            }
        )

        # Status message (every 1 second)
        if tick % 4 == 0:
            await broadcast_json(robot_status())


async def camera_pull_loop(stream_url: str) -> None:
    """Receive one MJPEG stream and publish complete JPEG frames to viewers."""
    print("[SERVER] Camera MJPEG pull configured")
    async with httpx.AsyncClient(timeout=5.0) as client:
        while True:
            try:
                async with client.stream("GET", stream_url) as resp:
                    resp.raise_for_status()
                    buffer = bytearray()
                    async for chunk in resp.aiter_bytes():
                        buffer.extend(chunk)
                        while buffer:
                            start = buffer.find(b"\xff\xd8")
                            if start == -1:
                                # The start marker can straddle two chunks.
                                del buffer[:-1]
                                break
                            del buffer[:start]
                            end = buffer.find(b"\xff\xd9", 2)
                            if end == -1 and len(buffer) <= MAX_CAMERA_FRAME_BYTES:
                                break
                            if end == -1 or end + 2 > MAX_CAMERA_FRAME_BYTES:
                                # Discard the oversized frame's start and resynchronize.
                                del buffer[:2]
                                continue
                            state.update_frame(bytes(buffer[:end + 2]))
                            del buffer[:end + 2]
            except (httpx.HTTPError, OSError) as exc:
                print(f"[SERVER] Camera stream interrupted ({type(exc).__name__})")
            await asyncio.sleep(2.0)


async def camera_sensor_pull_loop(sensor_url: str) -> None:
    """Poll the optional simulator sensor independently of the video stream."""
    async with httpx.AsyncClient(timeout=1.0) as client:
        while True:
            try:
                response = await client.get(sensor_url)
                response.raise_for_status()
                data = response.json()
                state.update_thermal(float(data["temperature"]), float(data["ambient"]))
            except (httpx.HTTPError, ValueError, TypeError, KeyError):
                pass
            await asyncio.sleep(0.25)


async def send_pump(on: bool) -> None:
    """Switch the BiBoard MOSFET water pump ON or OFF."""
    state.pump_on = on
    if driver.studio_socket is not None:
        with contextlib.suppress(Exception):
            await driver.studio_socket.send_json({"type": "pump", "pin": PUMP_PIN, "on": on})
    else:
        await driver.send_command(f"W{PUMP_PIN} {1 if on else 0}")


async def hold_spray_loop() -> None:
    """Keep the MOSFET pump ON while RT is held, draining the 30s tank live."""
    tick_sec = 0.1
    drain_per_tick = (100.0 / TANK_EMPTY_SECONDS) * tick_sec
    elapsed = 0.0
    max_hold_sec = 5.0  # matches firmware safety cutoff
    try:
        if state.water_level_float <= 0.0:
            await broadcast_json({"type": "extinguish_state", "state": "empty"})
            return
        await broadcast_json({"type": "extinguish_state", "state": "spraying"})
        await send_pump(True)
        while elapsed < max_hold_sec and state.water_level_float > 0.0:
            await asyncio.sleep(tick_sec)
            elapsed += tick_sec
            state.water_level_float = max(0.0, state.water_level_float - drain_per_tick)
            new_pct = round(state.water_level_float)
            if new_pct != state.water_percent:
                state.water_percent = new_pct
                await broadcast_json(robot_status())
    finally:
        await send_pump(False)
        await broadcast_json({"type": "extinguish_state", "state": "done"})


async def stop_spray() -> None:
    """Immediately stop any active hold-to-spray task and turn the pump OFF."""
    if state.spray_task and not state.spray_task.done():
        state.spray_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await state.spray_task
    state.spray_task = None
    if state.pump_on:
        await send_pump(False)


async def simulate_extinguish_routine() -> None:
    """Extinguish routine with MOSFET pump control and 30-second water tank drain."""
    if state.water_level_float <= 0.0:
        await broadcast_json({"type": "extinguish_state", "state": "empty"})
        return

    await broadcast_json({"type": "extinguish_state", "state": "searching"})
    await driver.send_command("kwkR")  # scan right
    await asyncio.sleep(1.2)

    await broadcast_json({"type": "extinguish_state", "state": "positioning"})
    await driver.send_command("kwkR")  # turn around to rear nozzle
    await asyncio.sleep(1.5)
    await driver.send_command("kbalance")
    await asyncio.sleep(0.3)

    await broadcast_json({"type": "extinguish_state", "state": "spraying"})
    await driver.execute_action("kpee")  # lift leg in pee pose to spray
    await asyncio.sleep(0.4)

    tick_sec = 0.1
    drain_per_tick = (100.0 / TANK_EMPTY_SECONDS) * tick_sec
    elapsed = 0.0
    try:
        await send_pump(True)
        while elapsed < SPRAY_BURST_SECONDS and state.water_level_float > 0.0:
            await asyncio.sleep(tick_sec)
            elapsed += tick_sec
            state.water_level_float = max(0.0, state.water_level_float - drain_per_tick)
            new_pct = round(state.water_level_float)
            if new_pct != state.water_percent:
                state.water_percent = new_pct
                await broadcast_json(robot_status())
    finally:
        await send_pump(False)

    await driver.send_command("kbalance")
    await broadcast_json({"type": "extinguish_state", "state": "done"})
    await broadcast_json({"type": "fire_out"})


_lifespan_refs = 0
_background_tasks: list[asyncio.Task] = []


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # With --https-port two listeners share this app (and its state): start background tasks once.
    global _lifespan_refs
    _lifespan_refs += 1
    if _lifespan_refs == 1:
        _background_tasks.append(asyncio.create_task(telemetry_loop()))
        _background_tasks.append(asyncio.create_task(driver.start()))
        _background_tasks.append(asyncio.create_task(drive_watchdog()))
        _start_camera_pull()
    try:
        yield
    finally:
        _lifespan_refs -= 1
        if _lifespan_refs == 0:
            async with control_lock:
                if control_client is not None:
                    await stop_control()
            await driver.stop()
            for task in _background_tasks:
                task.cancel()
            await asyncio.gather(*_background_tasks, return_exceptions=True)
            _background_tasks.clear()


def _start_camera_pull() -> None:
    camera_ip = os.getenv("CAMERA_IP", "").strip()
    stream_url = os.getenv("CAMERA_STREAM_URL", "").strip()
    sensor_url = os.getenv("CAMERA_SENSOR_URL", "").strip()
    if not stream_url and camera_ip:
        stream_url = f"http://{camera_ip}:81/stream"

    if stream_url and not driver.studio_mode:
        _background_tasks.append(asyncio.create_task(camera_pull_loop(stream_url)))
    if stream_url and sensor_url:
        _background_tasks.append(asyncio.create_task(camera_sensor_pull_loop(sensor_url)))


app = FastAPI(title="Marshall Bittle X Server", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_class=HTMLResponse)
async def serve_index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/stream")
async def mjpeg_stream():
    """
    Serve the multipart MJPEG video stream to browsers (`https://<laptop-ip>/stream`
    as specified in `docs/interfaces.md`).
    """

    async def generate():
        last_sent_seq = -1
        while True:
            if state.frame_seq == last_sent_seq:
                try:
                    await asyncio.wait_for(state.frame_event.wait(), timeout=0.5)
                except TimeoutError:
                    pass
            last_sent_seq = state.frame_seq
            jpeg = state.latest_jpeg
            header = (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n"
                b"Content-Length: " + str(len(jpeg)).encode() + b"\r\n\r\n"
            )
            yield header + jpeg + b"\r\n"

    return StreamingResponse(
        generate(),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
    )


@app.get("/frame.jpg")
async def single_frame():
    """Return the latest JPEG frame (used by Three.js / WebXR fallback loader)."""
    return Response(
        content=state.latest_jpeg,
        media_type="image/jpeg",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Access-Control-Allow-Origin": "*",
        },
    )


@app.post("/api/camera/frame")
async def post_camera_frame(request: Request):
    """Receive raw JPEG frames from the camera or the Studio workbench."""
    from_studio = request.headers.get("origin") in STUDIO_ORIGINS
    if from_studio != driver.studio_mode:
        return JSONResponse({"ok": False}, status_code=403)
    if from_studio and (not request.client or request.client.host not in ("127.0.0.1", "::1")):
        return JSONResponse({"ok": False}, status_code=403)
    body = await request.body()
    if body:
        state.update_frame(body)
        return JSONResponse({"ok": True, "seq": state.frame_seq})
    return JSONResponse({"ok": False}, status_code=400)


@app.post("/api/sensor")
async def post_sensor(request: Request):
    """
    Real heat sensor ingest: the BiBoard (MLX90614 over I2C) POSTs
    {"temperature": <object degC>, "ambient": <ambient degC>} over WiFi.
    """
    try:
        data = await request.json()
        temperature = float(data["temperature"])
        ambient = float(data["ambient"])
    except (ValueError, KeyError, TypeError):
        return JSONResponse({"ok": False, "error": "need numeric temperature and ambient"}, status_code=400)
    # MLX90614 range is -70..380 degC for the object, -40..125 degC for the ambient/die
    if not (-70.0 <= temperature <= 380.0 and -40.0 <= ambient <= 125.0):
        return JSONResponse({"ok": False, "error": "reading out of sensor range"}, status_code=400)
    state.update_thermal(temperature, ambient, live=True)

    # Auto-discover dog BiBoard IP and connect WebSocket for driving
    if request.client and request.client.host:
        client_ip = request.client.host
        if client_ip not in ("127.0.0.1", "::1") and not driver.is_connected:
            driver.connect_ip(client_ip)

    return JSONResponse({"ok": True, "level": state.fire_level})


@app.post("/api/water/refill")
async def post_water_refill():
    """Reset the simulated water tank level to 100% after refilling."""
    state.water_level_float = 100.0
    state.water_percent = 100
    await broadcast_json(robot_status())
    return JSONResponse({"ok": True, "water": state.water_percent})


@app.websocket("/ws/camera")
async def ws_camera_ingest(ws: WebSocket):
    """
    WebSocket PUSH endpoint: accepts binary JPEG frames and JSON thermal sensor readings
    from the XIAO ESP32-S3 camera or the camera simulator over WiFi.
    """
    await ws.accept()
    print(f"[SERVER] Camera stream connected from {ws.client}")
    try:
        while True:
            msg = await ws.receive()
            if msg.get("type") == "websocket.disconnect":
                break
            if msg.get("bytes") and not driver.studio_mode:
                state.update_frame(msg["bytes"])
            elif msg.get("text"):
                try:
                    data = json.loads(msg["text"])
                    if data.get("type") == "sensor":
                        state.update_thermal(
                            data.get("temperature", 22.5),
                            data.get("ambient", 22.5),
                        )
                except json.JSONDecodeError:
                    pass
    except WebSocketDisconnect:
        pass
    except (RuntimeError, ConnectionResetError, OSError) as exc:
        print(f"[SERVER] Camera stream error: {exc}")
    finally:
        print("[SERVER] Camera stream disconnected")


@app.websocket("/ws/studio-serial")
async def ws_studio_serial(ws: WebSocket):
    """Attach the real serial writer owned by the local Studio browser."""
    if (
        not driver.studio_serial_mode
        or not ws.client
        or ws.client.host not in ("127.0.0.1", "::1")
        or ws.headers.get("origin") not in STUDIO_ORIGINS
    ):
        await ws.close(code=1008)
        return

    async with control_lock:
        if driver.studio_socket is not None:
            await ws.close(code=1008)
            return
        await ws.accept()
        driver.studio_socket = ws
    try:
        while True:
            msg = await ws.receive()
            if msg.get("type") == "websocket.disconnect":
                break
            text = msg.get("text")
            if not text:
                continue
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                continue
            if data.get("type") == "sensor":
                try:
                    temperature = float(data["temperature"])
                    ambient = float(data["ambient"])
                except (KeyError, TypeError, ValueError):
                    continue
                if -70.0 <= temperature <= 380.0 and -40.0 <= ambient <= 125.0:
                    state.update_thermal(temperature, ambient, live=True)
    finally:
        async with control_lock:
            driver.studio_socket = None
            await stop_control()


@app.websocket("/ws")
async def ws_client(ws: WebSocket):
    """
    Browser & Quest 2 WebXR WebSocket endpoint (`/ws` per `docs/interfaces.md`).
    Handles JSON commands (`drive`, `extinguish`, `stop`) and broadcasts `status`, `fire`,
    `extinguish_state`, and `fire_out` messages.
    Also supports `{"type": "subscribe_frames", "enabled": true}` to stream binary JPEG
    frames over the same WebSocket for high-FPS WebXR texture rendering.
    """
    global control_client, drive_deadline
    await ws.accept()
    state.clients.add(ws)
    frame_task: asyncio.Task | None = None
    try:
        await ws.send_json(robot_status())
        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue

            if not isinstance(msg, dict):
                continue
            msg_type = msg.get("type")
            if msg_type == "subscribe_frames":
                if msg.get("enabled", True):
                    if frame_task is None or frame_task.done():
                        frame_task = asyncio.create_task(send_subscribed_frames(ws))
                elif frame_task is not None:
                    frame_task.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await frame_task
                    frame_task = None
                continue

            async with control_lock:
                if msg_type == "stop":
                    await stop_spray()
                    await stop_control()
                    continue
                if msg_type == "spray":
                    active = bool(msg.get("active", False))
                    if active:
                        if not state.spray_task or state.spray_task.done():
                            state.spray_task = asyncio.create_task(hold_spray_loop())
                    else:
                        await stop_spray()
                    continue
                if driver.studio_serial_mode and not driver.is_connected:
                    continue
                if state.extinguish_task and not state.extinguish_task.done():
                    continue
                if msg_type == "drive":
                    try:
                        x = float(msg.get("x", 0.0))
                        y = float(msg.get("y", 0.0))
                    except (TypeError, ValueError, OverflowError):
                        continue
                    if not (math.isfinite(x) and math.isfinite(y) and abs(x) <= 1 and abs(y) <= 1):
                        continue
                    if x == y == 0 and control_client is not ws:
                        continue
                    turbo = bool(msg.get("turbo", False) or msg.get("speed") == "turbo")
                    control_client = ws
                    drive_deadline = time.monotonic() + DRIVE_TIMEOUT
                    state.last_drive = {"x": x, "y": y, "turbo": turbo}
                    mapping = await driver.update_drive(x, y, turbo=turbo)
                    if mapping.command == "kbalance":
                        drive_deadline = None
                elif msg_type == "action":
                    cmd = msg.get("command")
                    if isinstance(cmd, str) and cmd.strip() in ALLOWED_ACTIONS:
                        if drive_deadline is not None:
                            await stop_control()
                        control_client = ws
                        await driver.execute_action(cmd)
                elif msg_type == "extinguish":
                    if drive_deadline is not None:
                        await stop_control()
                    control_client = ws
                    state.extinguish_task = asyncio.create_task(simulate_extinguish_routine())
    except WebSocketDisconnect:
        pass
    finally:
        state.clients.discard(ws)
        if frame_task is not None:
            frame_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await frame_task
        async with control_lock:
            if control_client is ws:
                await stop_spray()
                await stop_control()



if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
if UI_ASSETS_DIR.exists():
    app.mount("/assets/ui", StaticFiles(directory=str(UI_ASSETS_DIR)), name="ui-assets")


async def serve_http_and_https(http_config: uvicorn.Config, https_config: uvicorn.Config) -> None:
    """Run an HTTP and an HTTPS listener in one process: browsers on either see the same live state."""
    http_server = uvicorn.Server(http_config)
    https_server = uvicorn.Server(https_config)

    # Only the first server owns the signal handlers; Ctrl+C stops both.
    @contextlib.contextmanager
    def _noop_signals():
        yield

    https_server.capture_signals = _noop_signals
    original_handle_exit = http_server.handle_exit

    def handle_exit(sig, frame):
        https_server.should_exit = True
        original_handle_exit(sig, frame)

    http_server.handle_exit = handle_exit
    await asyncio.gather(http_server.serve(), https_server.serve())


def main():
    parser = argparse.ArgumentParser(description="Marshall Bittle X Main Server")
    parser.add_argument("--host", default="0.0.0.0", help="Bind host (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000)")
    parser.add_argument("--ssl-certfile", default=None, help="Path to TLS certificate (.pem) for HTTPS/WebXR")
    parser.add_argument("--ssl-keyfile", default=None, help="Path to TLS private key (.pem) for HTTPS/WebXR")
    parser.add_argument(
        "--https-port",
        type=int,
        default=None,
        help="Also serve HTTPS on this port (needs --ssl-certfile/--ssl-keyfile). Shares state with --port.",
    )
    args = parser.parse_args()

    if args.https_port:
        if not (args.ssl_certfile and args.ssl_keyfile):
            parser.error("--https-port needs --ssl-certfile and --ssl-keyfile")
        http_config = uvicorn.Config(
            app, host=args.host, port=args.port, log_level="info", access_log=not driver.studio_mode
        )
        https_config = uvicorn.Config(
            app,
            host=args.host,
            port=args.https_port,
            ssl_certfile=args.ssl_certfile,
            ssl_keyfile=args.ssl_keyfile,
            log_level="info",
        )
        asyncio.run(serve_http_and_https(http_config, https_config))
        return

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        ssl_certfile=args.ssl_certfile,
        ssl_keyfile=args.ssl_keyfile,
        log_level="info",
        access_log=not driver.studio_mode,
    )


if __name__ == "__main__":
    main()
