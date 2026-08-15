"""
Player Experience flow — Mumbai Undercover journey from boot to gameplay.

Flows:
  - Story / Colaba: 15 steps (Studio Logo → Return to World/Lobby)
  - Multiplayer: 9 steps (Main Menu → Multiplayer → … → Results → Lobby)
"""

from __future__ import annotations

import json
from enum import StrEnum
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, Field

STORE_PATH = Path(".studioai/player_experience.json")

UNREAL_PROJECT = Path(r"L:\MumbaiUndercover\MumbaiUndercover\MumbaiUndercover.uproject")
CONTENT_DIR = UNREAL_PROJECT.parent / "Content"


class PlayerExperienceStep(StrEnum):
    STUDIO_LOGO = "Studio Logo"
    GAME_LOGO_ANIMATION = "Game Logo Animation"
    DISCLAIMER = "Disclaimer"
    OPENING_CREDITS = "Opening Credits"
    STARTUP_LOADING = "Startup Loading"
    MAIN_MENU = "Main Menu"
    CHARACTER_PROFILE = "Character / Profile"
    LOBBY = "Lobby"
    MODE_SELECTION = "Mode Selection"
    MISSION_SELECTION = "Mission Selection"
    GAMEPLAY_LOADING = "Gameplay Loading"
    GAMEPLAY = "Gameplay"
    MISSION_RESULT = "Mission Result"
    SAVE = "Save"
    RETURN_TO_WORLD = "Return to World / Lobby"


class StepRequirement(BaseModel):
    """What each step needs to be VERIFIED in Unreal."""

    widgets: list[str] = Field(default_factory=list)
    levels: list[str] = Field(default_factory=list)
    blueprints: list[str] = Field(default_factory=list)
    systems: list[str] = Field(default_factory=list)
    content_hints: list[str] = Field(default_factory=list)


class MultiplayerFlowStep(BaseModel):
    """Single step in the multiplayer flow (supports duplicate display labels)."""

    step_id: str
    label: str
    requirements: StepRequirement = Field(default_factory=StepRequirement)


MULTIPLAYER_FLOW: list[MultiplayerFlowStep] = [
    MultiplayerFlowStep(step_id="MAIN_MENU", label="Main Menu", requirements=StepRequirement(
        widgets=["WBP_MainMenu", "WBP_MainMenuScreen"], content_hints=["MainMenu"],
    )),
    MultiplayerFlowStep(step_id="MULTIPLAYER", label="Multiplayer", requirements=StepRequirement(
        widgets=["WBP_MultiplayerMenu", "WBP_Multiplayer"], content_hints=["MultiplayerMenu", "Multiplayer"],
    )),
    MultiplayerFlowStep(step_id="MATCHMAKING", label="Matchmaking", requirements=StepRequirement(
        widgets=["WBP_Matchmaking", "WBP_MatchmakingScreen"],
        blueprints=["BP_MatchmakingSubsystem", "BP_Matchmaker"],
        systems=["Matchmaking", "OnlineSession"],
        content_hints=["Matchmaking", "Matchmaker"],
    )),
    MultiplayerFlowStep(step_id="LOBBY", label="Lobby", requirements=StepRequirement(
        widgets=["WBP_Lobby", "WBP_MultiplayerLobby"],
        blueprints=["BP_LobbyGameMode", "BP_LobbyPlayerState"],
        systems=["Lobby", "PlayerSession"],
        content_hints=["MultiplayerLobby", "Lobby"],
    )),
    MultiplayerFlowStep(step_id="READY", label="Ready", requirements=StepRequirement(
        widgets=["WBP_ReadyScreen", "WBP_LobbyReady"],
        systems=["ReadyCheck", "LobbyReady"],
        content_hints=["ReadyCheck", "LobbyReady"],
    )),
    MultiplayerFlowStep(step_id="LOADING", label="Loading", requirements=StepRequirement(
        widgets=["WBP_MultiplayerLoading", "WBP_LevelLoading"],
        systems=["NetworkTravel", "SeamlessTravel"],
        content_hints=["MultiplayerLoading", "NetworkLoading"],
    )),
    MultiplayerFlowStep(step_id="GAMEPLAY", label="Gameplay", requirements=StepRequirement(
        levels=["L_Colaba", "Colaba", "ColabaWorld"],
        blueprints=["BP_PlayerCharacter", "BP_MumbaiPlayer"],
        systems=["Replication", "PlayerController", "NetDriver"],
        content_hints=["Colaba", "MultiplayerGameMode"],
    )),
    MultiplayerFlowStep(step_id="RESULTS", label="Results", requirements=StepRequirement(
        widgets=["WBP_MatchResults", "WBP_MultiplayerResults"],
        systems=["MatchResults", "Scoreboard"],
        content_hints=["MatchResults", "MultiplayerResults"],
    )),
    MultiplayerFlowStep(step_id="RETURN_LOBBY", label="Lobby", requirements=StepRequirement(
        widgets=["WBP_Lobby", "WBP_MultiplayerLobby"],
        systems=["ReturnToLobby", "SessionTravel"],
        content_hints=["ReturnToLobby", "Lobby"],
    )),
]

PLAYER_EXPERIENCE_FLOW: list[PlayerExperienceStep] = list(PlayerExperienceStep)

COLABA_REQUIRED_STEPS: list[PlayerExperienceStep] = list(PLAYER_EXPERIENCE_FLOW)
MULTIPLAYER_REQUIRED_STEPS: list[MultiplayerFlowStep] = list(MULTIPLAYER_FLOW)


class _FlowStep(Protocol):
    @property
    def value(self) -> str: ...
    @property
    def name(self) -> str: ...


STEP_REQUIREMENTS: dict[PlayerExperienceStep, StepRequirement] = {
    PlayerExperienceStep.STUDIO_LOGO: StepRequirement(
        widgets=["WBP_StudioLogo", "WBP_StartupLogo"],
        content_hints=["StudioLogo", "StartupLogo"],
    ),
    PlayerExperienceStep.GAME_LOGO_ANIMATION: StepRequirement(
        widgets=["WBP_GameLogo"],
        content_hints=["GameLogo", "LogoAnim"],
    ),
    PlayerExperienceStep.DISCLAIMER: StepRequirement(
        widgets=["WBP_Disclaimer"],
        content_hints=["Disclaimer"],
    ),
    PlayerExperienceStep.OPENING_CREDITS: StepRequirement(
        widgets=["WBP_Credits", "WBP_OpeningCredits"],
        content_hints=["Credits", "OpeningCredits"],
    ),
    PlayerExperienceStep.STARTUP_LOADING: StepRequirement(
        widgets=["WBP_StartupLoading", "WBP_LoadingScreen"],
        content_hints=["StartupLoading", "InitialLoading"],
    ),
    PlayerExperienceStep.MAIN_MENU: StepRequirement(
        widgets=["WBP_MainMenu", "WBP_MainMenuScreen"],
        levels=["L_MainMenu", "MainMenu"],
        content_hints=["MainMenu"],
    ),
    PlayerExperienceStep.CHARACTER_PROFILE: StepRequirement(
        widgets=["WBP_CharacterCreation", "WBP_CharacterProfile"],
        content_hints=["CharacterCreation", "CharacterProfile"],
    ),
    PlayerExperienceStep.LOBBY: StepRequirement(
        widgets=["WBP_Lobby", "WBP_MultiplayerLobby"],
        content_hints=["Lobby"],
    ),
    PlayerExperienceStep.MODE_SELECTION: StepRequirement(
        widgets=["WBP_ModeSelection", "WBP_ModeSelect"],
        content_hints=["ModeSelection", "ModeSelect"],
    ),
    PlayerExperienceStep.MISSION_SELECTION: StepRequirement(
        widgets=["WBP_MissionSelection", "WBP_MissionSelect"],
        content_hints=["MissionSelection", "MissionSelect"],
    ),
    PlayerExperienceStep.GAMEPLAY_LOADING: StepRequirement(
        widgets=["WBP_GameplayLoading", "WBP_LevelLoading"],
        content_hints=["GameplayLoading", "LevelLoading"],
    ),
    PlayerExperienceStep.GAMEPLAY: StepRequirement(
        levels=["L_Colaba", "Colaba", "ColabaWorld"],
        blueprints=["BP_PlayerCharacter", "BP_MumbaiPlayer"],
        systems=["PlayerController", "Input"],
        content_hints=["Colaba", "PlayerCharacter"],
    ),
    PlayerExperienceStep.MISSION_RESULT: StepRequirement(
        widgets=["WBP_MissionResult", "WBP_ResultsScreen"],
        content_hints=["MissionResult", "ResultsScreen"],
    ),
    PlayerExperienceStep.SAVE: StepRequirement(
        blueprints=["BP_SaveGame", "BP_SaveSystem"],
        systems=["SaveGame"],
        content_hints=["SaveGame", "SaveLoad"],
    ),
    PlayerExperienceStep.RETURN_TO_WORLD: StepRequirement(
        widgets=["WBP_Lobby"],
        systems=["WorldTransition", "PersistentLevel"],
        content_hints=["ReturnToWorld", "Lobby"],
    ),
}


class ExperienceStepStatus(BaseModel):
    order: int
    step: str
    step_id: str
    flow: str = "story"  # story | multiplayer
    status: str = "PLANNED"  # PLANNED, IN_PROGRESS, VERIFIED
    verified: bool = False
    required_assets: list[str] = Field(default_factory=list)
    found_in_unreal: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    progress_pct: float = 0.0


class PlayerExperienceTracker:
    """Tracks and verifies story + multiplayer player journeys."""

    def __init__(self, game_root: Path | str | None = None) -> None:
        self.game_root = Path(game_root) if game_root else UNREAL_PROJECT.parent
        self.content_dir = self.game_root / "Content"

    def get_flow(self, mode: str = "story") -> list[dict[str, Any]]:
        if mode == "multiplayer":
            return self.get_multiplayer_flow()
        return [
            {"order": i + 1, "step": s.value, "step_id": s.name, "flow": "story"}
            for i, s in enumerate(PLAYER_EXPERIENCE_FLOW)
        ]

    def get_multiplayer_flow(self) -> list[dict[str, Any]]:
        return [
            {"order": i + 1, "step": s.label, "step_id": s.step_id, "flow": "multiplayer"}
            for i, s in enumerate(MULTIPLAYER_FLOW)
        ]

    def _scan_content_names(self) -> set[str]:
        """Collect asset stem names from Unreal Content folder."""
        names: set[str] = set()
        if not self.content_dir.exists():
            return names
        for ext in (".uasset", ".umap"):
            for path in self.content_dir.rglob(f"*{ext}"):
                names.add(path.stem)
                # Also add partial path segments for fuzzy match
                rel = path.relative_to(self.content_dir)
                names.add(str(rel.with_suffix("")).replace("\\", "/"))
        return names

    def _check_requirement(self, hint: str, content_names: set[str]) -> bool:
        hint_lower = hint.lower()
        for name in content_names:
            if hint_lower in name.lower():
                return True
        return False

    def evaluate_flow_step(
        self,
        step_id: str,
        label: str,
        order: int,
        content_names: set[str],
        req: StepRequirement,
        flow: str,
    ) -> ExperienceStepStatus:
        required: list[str] = []
        found: list[str] = []
        missing: list[str] = []

        all_hints = req.widgets + req.levels + req.blueprints + req.systems + req.content_hints
        for hint in all_hints:
            required.append(hint)
            if self._check_requirement(hint, content_names):
                found.append(hint)
            else:
                missing.append(hint)

        progress = round(len(found) / len(required) * 100, 1) if required and found else 0.0
        verified = bool(required) and progress >= 100.0
        status = "VERIFIED" if verified else ("IN_PROGRESS" if found else "PLANNED")

        return ExperienceStepStatus(
            order=order,
            step=label,
            step_id=step_id,
            flow=flow,
            status=status,
            verified=verified,
            required_assets=required,
            found_in_unreal=found,
            missing=missing,
            progress_pct=progress,
        )

    def evaluate_step(
        self,
        step: PlayerExperienceStep,
        order: int,
        content_names: set[str],
    ) -> ExperienceStepStatus:
        req = STEP_REQUIREMENTS.get(step, StepRequirement())
        return self.evaluate_flow_step(step.name, step.value, order, content_names, req, "story")

    def evaluate_multiplayer_step(
        self,
        flow_step: MultiplayerFlowStep,
        order: int,
        content_names: set[str],
    ) -> ExperienceStepStatus:
        return self.evaluate_flow_step(
            flow_step.step_id, flow_step.label, order, content_names,
            flow_step.requirements, "multiplayer",
        )

    def get_all_steps(self) -> list[ExperienceStepStatus]:
        content_names = self._scan_content_names()
        return [
            self.evaluate_step(step, i + 1, content_names)
            for i, step in enumerate(PLAYER_EXPERIENCE_FLOW)
        ]

    def get_multiplayer_status(self) -> list[ExperienceStepStatus]:
        content_names = self._scan_content_names()
        return [
            self.evaluate_multiplayer_step(step, i + 1, content_names)
            for i, step in enumerate(MULTIPLAYER_FLOW)
        ]

    def get_colaba_status(self) -> list[ExperienceStepStatus]:
        """All 15 story steps required for Colaba vertical slice."""
        return self.get_all_steps()

    def _flow_summary(self, steps: list[ExperienceStepStatus], milestone: str, playable_threshold: int) -> dict[str, Any]:
        verified = sum(1 for s in steps if s.verified)
        in_progress = sum(1 for s in steps if s.status == "IN_PROGRESS")
        return {
            "milestone": milestone,
            "total_steps": len(steps),
            "verified": verified,
            "in_progress": in_progress,
            "planned": len(steps) - verified - in_progress,
            "progress_pct": round(verified / len(steps) * 100, 1) if steps else 0.0,
            "is_playable_flow": verified >= playable_threshold,
        }

    def summary(self) -> dict[str, Any]:
        story_steps = self.get_colaba_status()
        mp_steps = self.get_multiplayer_status()
        story = self._flow_summary(story_steps, "COLABA VERTICAL SLICE", 12)
        multiplayer = self._flow_summary(mp_steps, "MULTIPLAYER FLOW", 7)
        return {
            **story,
            "colaba_required": len(COLABA_REQUIRED_STEPS),
            "colaba_verified": story["verified"],
            "colaba_in_progress": story["in_progress"],
            "colaba_planned": story["planned"],
            "colaba_progress_pct": story["progress_pct"],
            "multiplayer": multiplayer,
            "rule": "Each step requires Unreal widgets/levels/systems — not just design docs.",
        }

    def overview(self) -> dict[str, Any]:
        story_steps = self.get_colaba_status()
        mp_steps = self.get_multiplayer_status()
        return {
            "flow": self.get_flow("story"),
            "multiplayer_flow": self.get_multiplayer_flow(),
            "steps": [s.model_dump() for s in story_steps],
            "multiplayer_steps": [s.model_dump() for s in mp_steps],
            "summary": self.summary(),
        }

    def save_snapshot(self) -> None:
        STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
        STORE_PATH.write_text(json.dumps(self.overview(), indent=2), encoding="utf-8")
