"""
Unreal Engine Editor Launcher.

Detects whether the Unreal Editor is running and launches it
with the Mumbai Undercover project if not already open.

Detection strategy (two-tier, most reliable first):
  1. tasklist / WMI process check  — OS-level, always accurate
  2. Heartbeat file freshness      — confirms StudioAI plugin is connected

Launch strategy:
  - subprocess.Popen with ShellExecuteEx (bypasses UAC restrictions)
  - Falls back to standard Popen if ShellExecuteEx unavailable
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any

# ── Configuration ─────────────────────────────────────────────────────────────

UPROJECT_PATH = Path(r"L:\MumbaiUndercover\MumbaiUndercover\MumbaiUndercover.uproject")
HEARTBEAT_PATH = Path(r"L:\MumbaiUndercover\StudioAi\.studioai\unreal_editor_heartbeat.json")

# Override via env var
_EDITOR_EXE_OVERRIDE = os.environ.get("UNREAL_EDITOR_EXE", "")

# Confirmed installed path (UE 5.8 on this machine)
_KNOWN_UE58_EXE = Path(r"C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe")

# Known locations to search for UnrealEditor.exe
_SEARCH_ROOTS = [
    r"C:\Program Files\Epic Games",
    r"D:\Epic Games",
    r"D:\Program Files\Epic Games",
    r"E:\Epic Games",
    r"E:\Program Files\Epic Games",
    r"F:\Epic Games",
]

# Heartbeat file is considered fresh within this window (generous — UE bridge
# writes every 2 s but may skip ticks when the editor is busy loading)
_HEARTBEAT_STALE_SECONDS = 120.0


# ── Executable Discovery ──────────────────────────────────────────────────────

def _read_engine_version() -> str:
    """Read EngineAssociation from .uproject (e.g. '5.8')."""
    try:
        data = json.loads(UPROJECT_PATH.read_text(encoding="utf-8"))
        return data.get("EngineAssociation", "")
    except Exception:
        return ""


def _find_editor_exe() -> str | None:
    """Search for UnrealEditor.exe on disk — fast path first."""
    if _EDITOR_EXE_OVERRIDE and Path(_EDITOR_EXE_OVERRIDE).exists():
        return _EDITOR_EXE_OVERRIDE

    # Fast path: confirmed install location for this machine
    if _KNOWN_UE58_EXE.exists():
        return str(_KNOWN_UE58_EXE)

    # Registry lookup (set by Epic Games Launcher on Windows)
    try:
        import winreg
        ver = _read_engine_version()
        for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            for subkey in (
                rf"SOFTWARE\EpicGames\Unreal Engine\{ver}",
                r"SOFTWARE\EpicGames\Unreal Engine",
            ):
                try:
                    with winreg.OpenKey(hive, subkey) as k:
                        install_dir, _ = winreg.QueryValueEx(k, "InstalledDirectory")
                        candidate = Path(install_dir) / "Engine" / "Binaries" / "Win64" / "UnrealEditor.exe"
                        if candidate.exists():
                            return str(candidate)
                except FileNotFoundError:
                    continue
    except ImportError:
        pass

    # Filesystem search
    ver = _read_engine_version()
    for root in _SEARCH_ROOTS:
        root_p = Path(root)
        if not root_p.exists():
            continue
        for folder in root_p.iterdir():
            if not folder.is_dir():
                continue
            candidate = folder / "Engine" / "Binaries" / "Win64" / "UnrealEditor.exe"
            if candidate.exists():
                if ver and ver.replace(".", "_") in folder.name:
                    return str(candidate)  # version-matched
                return str(candidate)       # first found fallback

    return None


# ── Status Detection (two-tier) ───────────────────────────────────────────────

def _is_process_running() -> bool:
    """OS-level check: is UnrealEditor.exe in the process list?"""
    try:
        result = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq UnrealEditor.exe", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=5,
        )
        return "UnrealEditor.exe" in result.stdout
    except Exception:
        return False


def _is_heartbeat_fresh() -> bool:
    """True if the StudioAI plugin has written a heartbeat recently."""
    if not HEARTBEAT_PATH.exists():
        return False
    try:
        data = json.loads(HEARTBEAT_PATH.read_text(encoding="utf-8"))
        ts = data.get("timestamp_unix", 0)
        return (time.time() - ts) < _HEARTBEAT_STALE_SECONDS
    except Exception:
        return False


def is_editor_running() -> bool:
    """
    True if Unreal Editor is currently running.

    Uses two checks:
      1. tasklist process scan   — detects any running UE instance
      2. heartbeat file          — confirms StudioAI plugin is active
    Either passing is enough to consider the editor 'running'.
    """
    return _is_process_running() or _is_heartbeat_fresh()


def get_editor_status() -> dict[str, Any]:
    """Return detailed editor status for the dashboard."""
    process_running = _is_process_running()
    heartbeat_fresh = _is_heartbeat_fresh()
    exe = _find_editor_exe()

    heartbeat_age: float | None = None
    current_map = ""
    if HEARTBEAT_PATH.exists():
        try:
            data = json.loads(HEARTBEAT_PATH.read_text(encoding="utf-8"))
            heartbeat_age = round(time.time() - data.get("timestamp_unix", 0), 1)
            current_map = data.get("current_map", "")
        except Exception:
            pass

    running = process_running or heartbeat_fresh
    if running and heartbeat_fresh:
        status_msg = f"Unreal Editor running — StudioAI plugin connected ({current_map})"
    elif running:
        status_msg = "Unreal Editor running — StudioAI plugin not yet connected (open project)"
    elif exe:
        status_msg = "Unreal Editor not running — will auto-launch on Execute Next Action"
    else:
        status_msg = "UnrealEditor.exe not found — install via Epic Games Launcher"

    return {
        "running": running,
        "process_running": process_running,
        "plugin_connected": heartbeat_fresh,
        "heartbeat_age_seconds": heartbeat_age,
        "current_map": current_map,
        "exe_found": exe is not None,
        "exe_path": exe,
        "message": status_msg,
    }



# ── Window Focus ──────────────────────────────────────────────────────────────

def _find_ue_windows() -> list[tuple[int, str]]:
    """Return list of (hwnd, title) for all visible UnrealEditor.exe windows."""
    import ctypes.wintypes
    user32 = ctypes.windll.user32
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_size_t, ctypes.c_size_t)

    pids = set()
    try:
        r = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq UnrealEditor.exe", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=5,
        )
        for line in r.stdout.strip().splitlines():
            parts = line.strip('"').split('","')
            if len(parts) >= 2:
                try:
                    pids.add(int(parts[1]))
                except ValueError:
                    pass
    except Exception:
        pass

    if not pids:
        return []

    windows: list[tuple[int, str]] = []

    def cb(hwnd: int, _: int) -> bool:
        pid = ctypes.wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids and user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                windows.append((hwnd, buf.value))
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return windows


def focus_editor() -> bool:
    """
    Bring the Unreal Editor main window to the foreground.

    Returns True if a window was successfully raised, False if no window
    is visible yet (UE is still loading) or on failure.
    """
    import ctypes.wintypes
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    SW_RESTORE     = 9
    HWND_TOPMOST   = -1
    HWND_NOTOPMOST = -2
    SWP_NOMOVE     = 0x0002
    SWP_NOSIZE     = 0x0001
    SWP_SHOWWINDOW = 0x0040

    windows = _find_ue_windows()
    if not windows:
        return False

    # Pick the window with the longest title — usually the main editor viewport
    hwnd, title = max(windows, key=lambda x: len(x[1]))

    try:
        # Restore if minimised
        user32.ShowWindow(hwnd, SW_RESTORE)
        time.sleep(0.05)

        # Briefly make it TOPMOST so it pops above everything
        user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                            SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)
        time.sleep(0.05)

        # Attach input threads so SetForegroundWindow works from background
        fg_hwnd = user32.GetForegroundWindow()
        fg_tid  = user32.GetWindowThreadProcessId(fg_hwnd, None)
        our_tid = kernel32.GetCurrentThreadId()
        attached = False
        if fg_tid and fg_tid != our_tid:
            user32.AttachThreadInput(fg_tid, our_tid, True)
            attached = True

        user32.SetForegroundWindow(hwnd)
        user32.BringWindowToTop(hwnd)
        user32.SetFocus(hwnd)

        if attached:
            user32.AttachThreadInput(fg_tid, our_tid, False)

        # Remove always-on-top flag
        user32.SetWindowPos(hwnd, HWND_NOTOPMOST, 0, 0, 0, 0,
                            SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)
        return True
    except Exception:
        return False


# ── Launch ────────────────────────────────────────────────────────────────────

def _launch_with_shell_execute(exe: str, uproject: str, elevated: bool = True) -> bool:
    """
    Use Windows ShellExecuteEx to open UE.

    elevated=True  → 'runas' verb  → triggers UAC prompt, runs as Administrator
    elevated=False → 'open'  verb  → normal user context
    """
    try:
        import ctypes
        SEE_MASK_NOCLOSEPROCESS = 0x00000040
        SW_SHOWNORMAL = 1

        class SHELLEXECUTEINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize",        ctypes.c_ulong),
                ("fMask",         ctypes.c_ulong),
                ("hwnd",          ctypes.c_void_p),
                ("lpVerb",        ctypes.c_wchar_p),
                ("lpFile",        ctypes.c_wchar_p),
                ("lpParameters",  ctypes.c_wchar_p),
                ("lpDirectory",   ctypes.c_wchar_p),
                ("nShow",         ctypes.c_int),
                ("hInstApp",      ctypes.c_void_p),
                ("lpIDList",      ctypes.c_void_p),
                ("lpClass",       ctypes.c_wchar_p),
                ("hkeyClass",     ctypes.c_void_p),
                ("dwHotKey",      ctypes.c_ulong),
                ("hIconOrMonitor",ctypes.c_void_p),
                ("hProcess",      ctypes.c_void_p),
            ]

        sei = SHELLEXECUTEINFO()
        sei.cbSize      = ctypes.sizeof(SHELLEXECUTEINFO)
        sei.fMask       = SEE_MASK_NOCLOSEPROCESS
        sei.hwnd        = None
        sei.lpVerb      = "runas" if elevated else "open"   # runas = run as admin
        sei.lpFile      = exe
        sei.lpParameters = f'"{uproject}"'
        sei.lpDirectory  = str(Path(exe).parent)
        sei.nShow        = SW_SHOWNORMAL

        result = ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei))
        return bool(result)
    except Exception:
        return False


def launch_editor(wait_for_ready: bool = False) -> dict[str, Any]:
    """
    Launch Unreal Editor with the Mumbai Undercover project.

    Returns:
      launched        — True if a new process was started
      already_running — True if UE was already open
      exe             — path to the editor executable used
      error           — error message if launch failed
    """
    if is_editor_running():
        return {"launched": False, "already_running": True, "exe": None, "error": None}

    exe = _find_editor_exe()
    if not exe:
        return {
            "launched": False,
            "already_running": False,
            "exe": None,
            "error": (
                "Could not locate UnrealEditor.exe. "
                "Set UNREAL_EDITOR_EXE env var or install via Epic Games Launcher."
            ),
        }

    if not UPROJECT_PATH.exists():
        return {
            "launched": False,
            "already_running": False,
            "exe": exe,
            "error": f".uproject not found: {UPROJECT_PATH}",
        }

    launched = False
    error: str | None = None

    # Strategy 1: ShellExecuteEx with elevation (runas = run as Administrator)
    # This shows a UAC prompt — UE5 needs admin to write to Program Files
    launched = _launch_with_shell_execute(exe, str(UPROJECT_PATH), elevated=True)

    # Strategy 2: ShellExecuteEx without elevation (normal user context)
    if not launched:
        launched = _launch_with_shell_execute(exe, str(UPROJECT_PATH), elevated=False)

    # Strategy 3: Standard subprocess Popen fallback
    if not launched:
        try:
            subprocess.Popen(
                [exe, str(UPROJECT_PATH)],
                creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
                close_fds=True,
                cwd=str(Path(exe).parent),
            )
            launched = True
        except Exception as exc:
            error = str(exc)

    if not launched:
        return {"launched": False, "already_running": False, "exe": exe, "error": error}

    if wait_for_ready:
        deadline = time.time() + 180  # UE takes up to 3 min to fully load
        while time.time() < deadline:
            if _is_process_running():
                break
            time.sleep(3)

    return {"launched": True, "already_running": False, "exe": exe, "error": None}


def ensure_running() -> dict[str, Any]:
    """
    Ensure UE Editor is running; launch it if not.
    Returns status dict (same shape as launch_editor).
    """
    if is_editor_running():
        return {"launched": False, "already_running": True, "exe": None, "error": None}
    return launch_editor(wait_for_ready=False)
