"""
StudioAI Unreal Engine Python Initialization Bridge.
Executed automatically by Unreal Engine Editor's Python plugin.
"""

import sys
from pathlib import Path

# Add StudioAI root to Python path inside Unreal Engine
studioai_root = Path(__file__).resolve().parents[3]
if str(studioai_root) not in sys.path:
    sys.path.insert(0, str(studioai_root))

try:
    import unreal

    unreal.log("StudioAI Python Integration Bridge loaded successfully in Unreal Engine Editor.")
except ImportError:
    pass
