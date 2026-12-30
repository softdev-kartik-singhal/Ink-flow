import asyncio
import os
import signal
import math
import json
import secrets
import sys
import time
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from inkflow.export import export
from inkflow.runtime import trace

app = FastAPI()
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)
records = {}
jobs = asyncio.Semaphore(2)


@app.middleware("http")
async def local(request: Request, call_next):
    if request.method != "GET" and request.headers.get("x-inkflow") != "studio":
        return PlainTextResponse("Local studio only", 403)
    try:
        response = await call_next(request)
    except TimeoutError:
        return PlainTextResponse("Request deadline exceeded", 408)
    response.headers["Cache-Control"] = "no-store"
    return response


async def body(req, limit=262144):
    data = bytearray()
    async with asyncio.timeout(15):
        async for chunk in req.stream():
            if len(data) + len(chunk) > limit:
                raise HTTPException(413, "Upload too large")
            data.extend(chunk)
    return data


async def payload(req):
    try:
        data = json.loads(await body(req))
        if not isinstance(data, dict):
            raise ValueError()
        json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
        return data
    except (ValueError, RecursionError):
        raise HTTPException(422, "Invalid JSON")


def expire():
    for key, row in list(records.items()):
        if row["expires"] <= time.monotonic():
            del records[key]


def get(key):
    expire()
    if not isinstance(key, str) or key not in records:
        raise HTTPException(404, "Diagram expired or missing")
    return records[key]


def create(graph, **extra):
    expire()
    if len(records) >= 32:
        raise HTTPException(429, "Delete a diagram or wait for expiry")
    key = secrets.token_urlsafe(24)
    records[key] = dict(
        id=key,
        graph=graph,
        revision=1,
        reviewed=False,
        expires=time.monotonic() + 3600,
        **extra,
    )
    asyncio.get_running_loop().call_later(3600, records.pop, key, None)
    return records[key]


@app.post("/api/diagrams")
async def new(req: Request):
    data = await payload(req)
    if data.get("demo") in ("parity", "swapped", "loop"):
        return create(json.loads(Path("fixtures", data["demo"] + ".json").read_text()))
    return create({"nodes": [], "edges": []})


@app.post("/api/photo")
async def photo(req: Request):
    raw = await body(req, 5 * 1024 * 1024)
    if jobs.locked():
        raise HTTPException(429, "Recognition busy, retry shortly")
    async with jobs:
        worker = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "studio.vision",
            stdin=-1,
            stdout=-1,
            start_new_session=True,
        )
        try:
            out, _ = await asyncio.wait_for(worker.communicate(raw), 25)
        except (TimeoutError, asyncio.CancelledError):
            if worker.returncode is None:
                os.killpg(worker.pid, signal.SIGKILL)
            await worker.wait()
            raise HTTPException(504, "Recognition deadline exceeded")
        if worker.returncode:
            raise HTTPException(422, "Cannot decode image or run recognition")
        result = json.loads(out)
        return create(result["graph"], prediction=result)


@app.get("/api/diagrams/{key}")
async def read_view(key: str):
    return get(key)


@app.delete("/api/diagrams/{key}")
async def delete(key: str):
    get(key)
    del records[key]
    return {"deleted": True}


def check(key, data):
    row = get(key)
    if type(data.get("revision")) is not int or row["revision"] != data["revision"]:
        raise HTTPException(409, "Stale revision. Reload saved diagram.")
    return row


@app.patch("/api/diagrams/{key}")
async def patch(key: str, req: Request):
    data = await payload(req)
    row = check(key, data)
    graph = data.get("graph")
    positions = data.get("positions", {})
    if (
        not isinstance(positions, dict)
        or len(positions) > 256
        or any(
            not isinstance(point, dict)
            or set(point) != {"x", "y"}
            or any(
                type(v) not in (int, float) or abs(v) > 1000000 or not math.isfinite(v)
                for v in point.values()
            )
            for point in positions.values()
        )
    ):
        raise HTTPException(422, "Invalid positions")
    try:
        export(graph)
    except ValueError as e:
        raise HTTPException(422, str(e))
    row.update(
        graph=graph,
        revision=row["revision"] + 1,
        reviewed=data.get("reviewed") is True,
        positions=data.get("positions", {}),
    )
    return row


async def reviewed(req):
    data = await payload(req)
    row = check(data.get("id"), data)
    if not row["reviewed"]:
        raise HTTPException(422, "Confirm all text and connections first")
    return row, data


@app.post("/api/trace")
async def run(req: Request):
    row, data = await reviewed(req)
    try:
        return dict(
            revision=row["revision"],
            **trace(row["graph"], data.get("inputs", {}), data.get("limit", 256)),
        )
    except ValueError as e:
        raise HTTPException(422, str(e))


@app.post("/api/export")
async def source(req: Request):
    row, _ = await reviewed(req)
    return PlainTextResponse(export(row["graph"]))


if Path("web/dist").is_dir():
    app.mount("/", StaticFiles(directory="web/dist", html=True))
