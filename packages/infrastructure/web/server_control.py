"""Control StudioAI uvicorn dev server (start / stop / restart / status)."""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
PID_FILE = REPO_ROOT / ".studioai" / "server.pid"
HOST = "127.0.0.1"
PORT = 8000
BASE_URL = f"http://{HOST}:{PORT}"

# Windows: detached background process
_CREATE_FLAGS = 0
if sys.platform == "win32":
    _CREATE_FLAGS = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined]


def _uvicorn_cmd() -> list[str]:
    return [
        sys.executable,
        "-m",
        "uvicorn",
        "packages.infrastructure.web.server:app",
        "--host",
        HOST,
        "--port",
        str(PORT),
        "--reload",
    ]


def is_port_open(host: str = HOST, port: int = PORT) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        try:
            out = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV"],
                capture_output=True,
                text=True,
                check=False,
            ).stdout
            return str(pid) in out
        except OSError:
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def write_pid_file(pid: int | None = None) -> None:
    PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    PID_FILE.write_text(str(pid or os.getpid()), encoding="utf-8")


def read_pid_file() -> int | None:
    if not PID_FILE.exists():
        return None
    try:
        return int(PID_FILE.read_text(encoding="utf-8").strip())
    except ValueError:
        return None


def get_status() -> dict:
    pid = read_pid_file()
    port_open = is_port_open()
    pid_running = pid is not None and _pid_alive(pid)
    running = port_open and (pid_running or pid is None)
    return {
        "running": running,
        "port_open": port_open,
        "pid": pid if pid_running else None,
        "host": HOST,
        "port": PORT,
        "url": BASE_URL,
        "dashboard_url": f"{BASE_URL}/dashboard/",
        "repo_root": str(REPO_ROOT),
    }


def start_server() -> dict:
    status = get_status()
    if status["port_open"]:
        return {
            "success": True,
            "status": "already_running",
            "message": f"Server already running at {BASE_URL}",
            **status,
        }

    PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    log_path = REPO_ROOT / ".studioai" / "server.log"
    log_file = open(log_path, "a", encoding="utf-8")  # noqa: SIM115
    proc = subprocess.Popen(
        _uvicorn_cmd(),
        cwd=str(REPO_ROOT),
        stdout=log_file,
        stderr=subprocess.STDOUT,
        creationflags=_CREATE_FLAGS,
        close_fds=False,
    )
    write_pid_file(proc.pid)

    for _ in range(20):
        time.sleep(0.25)
        if is_port_open():
            return {
                "success": True,
                "status": "started",
                "message": f"Server started at {BASE_URL}",
                "pid": proc.pid,
                "url": BASE_URL,
            }

    return {
        "success": False,
        "status": "start_timeout",
        "message": "Server process launched but port 8000 not responding yet",
        "pid": proc.pid,
    }


def _kill_pid(pid: int) -> None:
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, check=False)
    else:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass


def stop_server() -> dict:
    port_open = is_port_open()
    pid = read_pid_file()

    if not port_open:
        PID_FILE.unlink(missing_ok=True)
        return {
            "success": True,
            "status": "already_stopped",
            "message": "Server is not running",
        }

    if pid and _pid_alive(pid) and pid != os.getpid():
        _kill_pid(pid)
        PID_FILE.unlink(missing_ok=True)
        return {
            "success": True,
            "status": "stopped",
            "message": "Server process stopped",
            "pid": pid,
        }

    PID_FILE.unlink(missing_ok=True)
    schedule_shutdown()
    return {
        "success": True,
        "status": "stopping",
        "message": "Server shutting down…",
        "pid": os.getpid(),
    }


def schedule_shutdown(delay_sec: float = 0.4) -> None:
    """Stop the current process after a short delay (return HTTP response first)."""

    def _run() -> None:
        time.sleep(delay_sec)
        try:
            os.kill(os.getpid(), signal.SIGINT)
        except OSError:
            sys.exit(0)

    import threading

    threading.Thread(target=_run, name="StudioAI-ServerShutdown", daemon=True).start()


def schedule_restart(delay_start_sec: float = 2.0) -> None:
    """Spawn a fresh uvicorn after the current server exits."""

    helper = f"""
import subprocess, sys, time
time.sleep({delay_start_sec})
subprocess.Popen(
    {repr(_uvicorn_cmd())},
    cwd={repr(str(REPO_ROOT))},
    creationflags={_CREATE_FLAGS},
    stdout=open({repr(str(REPO_ROOT / ".studioai" / "server.log"))}, "a"),
    stderr=subprocess.STDOUT,
)
"""
    subprocess.Popen(
        [sys.executable, "-c", helper],
        cwd=str(REPO_ROOT),
        creationflags=_CREATE_FLAGS,
    )
    schedule_shutdown(delay_sec=0.5)


def restart_server() -> dict:
    if not is_port_open():
        result = start_server()
        result["status"] = "started"
        result["message"] = f"Server was offline — started at {BASE_URL}"
        return result

    schedule_restart()
    return {
        "success": True,
        "status": "restarting",
        "message": f"Server restarting — reload {BASE_URL}/dashboard/ in a few seconds",
        "url": BASE_URL,
    }
