"""
StudioAI Unreal Engine Python Initialization Bridge.

Executed automatically by Unreal Engine Editor's Python plugin.
"""

import os
import sys
from pathlib import Path

studioai_root = Path(__file__).resolve().parents[4]
os.environ.setdefault("STUDIOAI_ROOT", str(studioai_root))

if str(studioai_root) not in sys.path:
    sys.path.insert(0, str(studioai_root))

try:
    import unreal

    unreal.log("StudioAI Python Integration Bridge loaded successfully in Unreal Engine Editor.")

    try:
        from command_processor import poll_once, start_main_thread_poll, write_heartbeat  # type: ignore[import-not-found]

        write_heartbeat()
        processed = poll_once()
        if processed:
            unreal.log(f"StudioAI: processed {len(processed)} pending command(s) on startup")
        start_main_thread_poll()
    except Exception as exc:  # noqa: BLE001
        unreal.log_warning(f"StudioAI command processor not started: {exc}")
except ImportError:
    pass
