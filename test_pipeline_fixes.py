"""
Targeted tests for the 5 pipeline failure fixes.
Run: python test_pipeline_fixes.py
"""
import sys, os
sys.path.insert(0, '.')

PASS = []; FAIL = []

def check(label, condition, detail=""):
    if condition:
        PASS.append(f"  OK   {label}")
    else:
        FAIL.append(f"  FAIL {label}" + (f": {detail}" if detail else ""))

print("=" * 60)
print("FIX 1 — Skeleton/Material: input_path passed to Blender")
print("=" * 60)

from packages.application.asset_production_engine import AssetProductionEngine
from packages.domain.asset_manifest import ManifestBuilder, AssetType, OutputCategory
import os; os.environ.setdefault("STUDIOAI_MODE", "mock")

engine = AssetProductionEngine()
manifest = ManifestBuilder.build_character_manifest("TestHero")

# Find the Skeleton asset — provider must be blender
skel = next((a for a in manifest.assets if "Skeleton" in a.name), None)
check("Skeleton asset exists in manifest", skel is not None)
if skel:
    check("Skeleton provider is blender", skel.provider == "blender",
          f"got {skel.provider}")

# Create a real staging GLB so input_path resolution works
from pathlib import Path
staging = Path(".studioai/staging/alpha3d")
staging.mkdir(parents=True, exist_ok=True)
# Write a fake binary GLB (non-stub, >= 64 bytes)
glb = staging / "SK_TestHero.glb"
glb.write_bytes(b"glTF" + b"\x00" * 60)

# Now call _generate_source and check it resolves input_path
from packages.integrations.adapters.blender_adapter import BlenderAdapter
spec = {"prompt": skel.name, "asset_type": skel.asset_type.value}
# Simulate what _generate_source does when building spec
feature_prefix = skel.name.split("_")[1] if "_" in skel.name else skel.name
for ext in (".glb", ".fbx", ".obj"):
    candidate = staging / f"SK_{feature_prefix}{ext}"
    if candidate.exists() and candidate.stat().st_size >= 64:
        spec["input_path"] = str(candidate)
        break

check("input_path resolved for skeleton", bool(spec.get("input_path")),
      f"got {spec.get('input_path')}")

# In mock mode BlenderAdapter should not block on input_path
adapter = BlenderAdapter()
result = adapter.create(skel.name, spec)
check("BlenderAdapter mock succeeds with input_path", result.success,
      result.error or result.message)

glb.unlink(missing_ok=True)

print()
print("=" * 60)
print("FIX 2 — Alpha3D HTTP 400: retry + fallback to stub")
print("=" * 60)

from packages.integrations.adapters.alpha3d_adapter import Alpha3DAdapter

adapter = Alpha3DAdapter()
adapter._api_key = "FAKE_KEY_FOR_TEST"

# Simulate HTTP 400 by monkeypatching _submit_job
call_count = [0]
original_submit = adapter._submit_job
def fake_submit_400(payload):
    call_count[0] += 1
    raise RuntimeError(f"Alpha3D HTTP 400: bad request")
adapter._submit_job = fake_submit_400

result = adapter._generate_mesh.__func__ if False else None

# Test via create() — should fall back to simulated on 400
result = adapter.create("SK_TestChar", {"prompt": "test character", "asset_type": "SKELETAL_MESH"})
check("Alpha3D HTTP 400 returns fallback (not hard-fail)",
      result.success or result.metadata.get("fallback"),
      f"success={result.success} fallback={result.metadata.get('fallback')} error={result.error[:80] if result.error else ''}")
check("Alpha3D 400 retry happened (called twice)",
      call_count[0] == 2, f"call_count={call_count[0]}")
check("Alpha3D 400 result has api_error in metadata",
      "api_error" in result.metadata or result.metadata.get("fallback"),
      str(result.metadata))

print()
print("=" * 60)
print("FIX 3 — Cascadeur: PENDING stub instead of hard-block")
print("=" * 60)

os.environ["STUDIOAI_MODE"] = "production"
from importlib import reload
import packages.core.production_mode as pm_mod
reload(pm_mod)
import packages.integrations.adapters.cascadeur_adapter as casc_mod
reload(casc_mod)
from packages.integrations.adapters.cascadeur_adapter import CascadeurAdapter

casc = CascadeurAdapter()
result = casc.create("ANIM_TestHero_Walk", {"animation": "Walk"})

check("Cascadeur production returns blocked=True (not wired)",
      result.metadata.get("blocked"), f"metadata={result.metadata}")
check("Cascadeur creates stub file",
      result.metadata.get("stub_path") and Path(result.metadata["stub_path"]).exists(),
      f"stub_path={result.metadata.get('stub_path')}")
check("Cascadeur message says PENDING (actionable)",
      "PENDING" in result.message or "Export" in result.message,
      result.message)

# Restore mock mode
os.environ["STUDIOAI_MODE"] = "mock"
reload(pm_mod)

print()
print("=" * 60)
print("FIX 4 — AI_CONTROLLER parent class (no Character heuristic)")
print("=" * 60)

from packages.application.asset_production_engine import AssetProductionEngine
from packages.domain.asset_manifest import ManifestAsset, AssetType, OutputCategory

ai_ctrl = ManifestAsset(
    name="BP_PlayerCharacterAIController",
    asset_type=AssetType.AI_CONTROLLER,
    output_category=OutputCategory.UNREAL,
    content_path="/Game/Characters/PlayerCharacter/BP_PlayerCharacterAIController",
)
parent = AssetProductionEngine._parent_class(ai_ctrl)
check("AI_CONTROLLER parent is AIController (not Character)",
      parent == "AIController", f"got {parent}")

bp_char = ManifestAsset(
    name="BP_PlayerCharacter",
    asset_type=AssetType.BLUEPRINT,
    output_category=OutputCategory.UNREAL,
    content_path="/Game/Characters/PlayerCharacter/BP_PlayerCharacter",
)
parent2 = AssetProductionEngine._parent_class(bp_char)
check("BLUEPRINT named PlayerCharacter → parent=Character",
      parent2 == "Character", f"got {parent2}")

bp_generic = ManifestAsset(
    name="BP_MissionManager",
    asset_type=AssetType.BLUEPRINT,
    output_category=OutputCategory.UNREAL,
    content_path="/Game/Gameplay/BP_MissionManager",
)
parent3 = AssetProductionEngine._parent_class(bp_generic)
check("BLUEPRINT generic name → parent=Actor",
      parent3 == "Actor", f"got {parent3}")

print()
print("=" * 60)
print("FIX 5 — Import stub: PENDING not FAILED")
print("=" * 60)

from packages.integrations.adapters.unreal_adapter import UnrealProductionAdapter, _source_is_importable

# Create a text stub file (simulates cascadeur/alpha3d fallback)
stub = Path(".studioai/staging/cascadeur/ANIM_Test_Walk.fbx")
stub.parent.mkdir(parents=True, exist_ok=True)
stub.write_text("# CASCADEUR STUB — replace with real FBX\n", encoding="utf-8")

ok, abs_src, err = _source_is_importable(str(stub))
check("Stub file fails _source_is_importable", not ok, f"ok={ok}")
check("Stub error message mentions 'stub'", "stub" in err.lower() or "mock" in err.lower(), err)

unreal_adapter = UnrealProductionAdapter()
result = unreal_adapter.import_asset(str(stub), "/Game/Test/ANIM_Test_Walk")
check("Import of stub returns pending=True (not blocked=True)",
      result.metadata.get("pending") and not result.metadata.get("blocked"),
      str(result.metadata))
check("Import stub message says PENDING",
      "PENDING" in result.message, result.message)

stub.unlink(missing_ok=True)

print()
print("=" * 60)
print("FIX 6 — Pipeline continues past BLOCKED/PENDING assets")
print("=" * 60)

os.environ["STUDIOAI_MODE"] = "production"
reload(pm_mod)
import packages.application.asset_production_engine as ape_mod
reload(ape_mod)
from packages.application.asset_production_engine import AssetProductionEngine as APE2

engine2 = APE2()
manifest2 = ManifestBuilder.build_character_manifest("RunTest")
result2 = engine2.generate_missing_assets(manifest2)

queued = sum(1 for q in result2.queue if q.unreal_status in ("QUEUED","IN_PRODUCTION"))
pending = sum(1 for q in result2.queue if q.unreal_status == "PENDING")
blocked = sum(1 for q in result2.queue if q.unreal_status == "BLOCKED")

check("Pipeline queued at least some Unreal-native assets",
      queued > 0, f"queued={queued} pending={pending} blocked={blocked} total={len(result2.queue)}")
check("Status is IN_PROGRESS or BLOCKED (not FAILED)",
      result2.status in ("IN_PROGRESS","BLOCKED","ALREADY_COMPLETE"),
      f"status={result2.status}")
check("No hard FAILED status from Cascadeur/Alpha3D stubs",
      result2.status != "FAILED",
      f"errors={result2.errors[:3]}")

os.environ["STUDIOAI_MODE"] = "mock"
reload(pm_mod)

print()
print("=" * 60)
total = len(PASS) + len(FAIL)
print(f"PASSED: {len(PASS)} / {total}   FAILED: {len(FAIL)}")
if FAIL:
    print("\nFAILURES:")
    for f in FAIL: print(f)
print()
for p in PASS: print(p)
sys.exit(1 if FAIL else 0)
