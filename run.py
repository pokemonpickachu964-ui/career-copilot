#!/usr/bin/env python3
"""CareerCopilot launcher.  Usage: python run.py [serve|start|stop|status]

serve  (default) run in the foreground: for a laptop or an agent's process tool
start  run detached, return once /api/health answers
stop   stop the server this folder started (never any other process)
status show whether it is running
"""
import hashlib
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Python 3.10 or newer is required (3.11 to 3.13 recommended).")

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
VENV = ROOT / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
STATE = ROOT / ".server.json"
LOG = ROOT / "server.log"
APP = "careercopilot"
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # skip proxies


def venv_works():
    try:
        cmd = [str(PY), "-m", "pip", "--version"]
        return subprocess.run(cmd, capture_output=True).returncode == 0
    except OSError:
        return False


def setup():
    """Create .venv and install packages; rebuild a venv copied from another machine."""
    req = BACKEND / "requirements.txt"
    stamp = VENV / ".requirements.sha"
    digest = hashlib.sha256(req.read_bytes()).hexdigest()
    if not venv_works():
        shutil.rmtree(VENV, ignore_errors=True)
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])
    if not stamp.exists() or stamp.read_text() != digest:
        print("Installing Python packages (first run only)...", flush=True)
        subprocess.check_call(
            [str(PY), "-m", "pip", "install", "--no-input", "-q", "-r", str(req)])
        stamp.write_text(digest)


def health(port):
    try:
        with DIRECT.open(f"http://127.0.0.1:{port}/api/health", timeout=2) as res:
            data = json.load(res)
        return data if data.get("app") == APP else None
    except Exception:
        return None


def running():
    """(port, health) of this folder's server if it is up, else None."""
    try:
        port = json.loads(STATE.read_text())["port"]
    except (OSError, ValueError, KeyError):
        return None
    info = health(port)
    return (port, info) if info else None


def is_free(port):
    with socket.socket() as probe:
        probe.settimeout(0.5)
        if probe.connect_ex(("127.0.0.1", port)) == 0:
            return False
    with socket.socket() as sock:
        if os.name != "nt":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("0.0.0.0", port))
            return True
        except OSError:
            return False


def pick_port():
    for candidate in (os.environ.get("PORT"), 3000, 8080, 8001, 8765, 5173):
        if candidate and is_free(int(candidate)):
            return int(candidate)
    with socket.socket() as sock:
        sock.bind(("0.0.0.0", 0))
        return sock.getsockname()[1]


def command(port):
    return [str(PY), "-m", "uvicorn", "app.main:app",
            "--host", "0.0.0.0", "--port", str(port)]


def serve():
    setup()
    if running():
        stop()
    port = pick_port()
    STATE.write_text(json.dumps({"port": port}))
    print(f"Starting CareerCopilot: http://localhost:{port}", flush=True)
    if os.name != "nt":
        os.chdir(BACKEND)
        os.execv(str(PY), command(port))  # one process, so no orphan holds the port
    try:
        sys.exit(subprocess.call(command(port), cwd=BACKEND))
    except KeyboardInterrupt:
        pass


def start():
    found = running()
    if found:
        print(f"Already running on port {found[0]} (run 'stop' first to restart).")
        return
    setup()
    port = pick_port()
    STATE.write_text(json.dumps({"port": port}))
    detach = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
              if os.name == "nt" else {"start_new_session": True})
    with LOG.open("w") as log:
        proc = subprocess.Popen(command(port), cwd=BACKEND, stdin=subprocess.DEVNULL,
                                stdout=log, stderr=subprocess.STDOUT, **detach)
    for _ in range(120):
        if health(port):
            print(f"READY port={port} url=http://localhost:{port}")
            return
        if proc.poll() is not None:
            break
        time.sleep(0.5)
    print(LOG.read_text(errors="replace")[-3000:])
    sys.exit("Server did not become healthy. The end of server.log is above.")


def stop():
    found = running()
    if found:
        port, info = found
        os.kill(info["pid"], signal.SIGTERM)  # the pid our own server reported
        for _ in range(50):
            if not health(port):
                break
            time.sleep(0.2)
        print(f"Stopped the server on port {port}.")
    else:
        print("No running server found.")
    STATE.unlink(missing_ok=True)


def status():
    found = running()
    print(f"Running on port {found[0]}" if found else "Not running")


if __name__ == "__main__":
    actions = {"serve": serve, "start": start, "stop": stop, "status": status}
    name = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if name not in actions:
        sys.exit(__doc__)
    actions[name]()
