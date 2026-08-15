"""
Unreal Engine Integration Tool Abstraction.
"""

import os
from pathlib import Path
from typing import Any

from loguru import logger

from packages.core.production_mode import is_mock_mode, is_production_mode
from packages.infrastructure.tools.base import BaseTool
from packages.infrastructure.tools.shell_tool import ShellTool


class UnrealTool(BaseTool):
    """Encapsulates Unreal Engine build, cook, test, and packaging automation commands."""

    name = "UnrealTool"
    description = "Automates Unreal Engine project builds, cooking, packaging, and test runs."

    def __init__(self, engine_path: Path | str | None = None) -> None:
        env_path = os.environ.get("UNREAL_ENGINE_PATH")
        resolved = engine_path or env_path
        self.engine_path = Path(resolved) if resolved else None
        self.shell = ShellTool()

    def build_project(self, uproject_path: str, config: str = "Development") -> dict[str, Any]:
        """Builds the Unreal Engine project targets using RunUAT or UnrealBuildTool."""
        logger.info(f"UnrealTool building project: {uproject_path} [{config}]")

        if not self.engine_path or not self.engine_path.exists():
            if is_production_mode():
                return {
                    "success": False,
                    "exit_code": -1,
                    "stdout": "",
                    "stderr": "BUILD BLOCKED: UNREAL_ENGINE_PATH not configured",
                    "status": "UNKNOWN",
                }
            logger.info("UnrealTool (Mock): Engine path not configured. Simulating build.")
            return {
                "success": True,
                "exit_code": 0,
                "stdout": "Build Succeeded (Simulated RunUAT)",
                "stderr": "",
                "status": "SIMULATED",
            }

        uat_script = self.engine_path / "Engine" / "Build" / "BatchFiles" / "RunUAT.bat"
        cmd = f'"{uat_script}" BuildCookRun -project="{uproject_path}" -noP4 -clientconfig={config} -build'
        return self.shell.run_command(cmd, timeout_seconds=300)

    def run_tests(self, uproject_path: str, test_name: str = "All") -> dict[str, Any]:
        """Runs Unreal Engine automation tests."""
        logger.info(f"UnrealTool running automation tests: {test_name}")
        if is_production_mode():
            if not self.engine_path or not self.engine_path.exists():
                return {
                    "success": False,
                    "exit_code": -1,
                    "stdout": "",
                    "stderr": "TEST NOT RUN: UNREAL_ENGINE_PATH not configured",
                    "status": "NOT_RUN",
                }
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": "TEST NOT RUN: Unreal automation test runner not yet implemented",
                "status": "NOT_RUN",
            }
        return {
            "success": True,
            "exit_code": 0,
            "stdout": f"Passed automation test suite: {test_name} (SIMULATED)",
            "stderr": "",
            "status": "SIMULATED",
        }

    def generate_npc(self, npc_name: str) -> dict[str, str]:
        """Generates Unreal Engine 5 C++ NPC AI Controller and Character headers & cpp code."""
        header_code = (
            f"// Fill out your copyright notice in the Description page of Project Settings.\n"
            f"#pragma once\n\n"
            f'#include "CoreMinimal.h"\n'
            f'#include "AIController.h"\n'
            f'#include "{npc_name}AIController.generated.h"\n\n'
            f"UCLASS()\n"
            f"class MUMBAIUNDERCOVER_API A{npc_name}AIController : public AAIController\n"
            f"{{\n"
            f"    GENERATED_BODY()\n"
            f"public:\n"
            f"    A{npc_name}AIController();\n"
            f"protected:\n"
            f"    virtual void BeginPlay() override;\n"
            f"}};\n"
        )
        cpp_code = (
            f'#include "{npc_name}AIController.h"\n\n'
            f"A{npc_name}AIController::A{npc_name}AIController()\n"
            f"{{\n"
            f"    PrimaryActorTick.bCanEverTick = true;\n"
            f"}}\n\n"
            f"void A{npc_name}AIController::BeginPlay()\n"
            f"{{\n"
            f"    Super::BeginPlay();\n"
            f"}}\n"
        )
        return {"header": header_code, "cpp": cpp_code}

    def generate_quest(self, quest_name: str) -> dict[str, str]:
        """Generates Unreal Engine 5 Quest System Data Structs and Objective Manager scaffolding."""
        header_code = (
            f"#pragma once\n\n"
            f'#include "CoreMinimal.h"\n'
            f'#include "GameFramework/Actor.h"\n'
            f'#include "{quest_name}QuestManager.generated.h"\n\n'
            f"USTRUCT(BlueprintType)\n"
            f"struct F{quest_name}Objective\n"
            f"{{\n"
            f"    GENERATED_BODY()\n"
            f"    UPROPERTY(EditAnywhere, BlueprintReadWrite)\n"
            f"    FString ObjectiveDescription;\n"
            f"    UPROPERTY(EditAnywhere, BlueprintReadWrite)\n"
            f"    bool bIsCompleted = false;\n"
            f"}};\n\n"
            f"UCLASS()\n"
            f"class MUMBAIUNDERCOVER_API A{quest_name}QuestManager : public AActor\n"
            f"{{\n"
            f"    GENERATED_BODY()\n"
            f"public:\n"
            f"    A{quest_name}QuestManager();\n"
            f"}};\n"
        )
        cpp_code = (
            f'#include "{quest_name}QuestManager.h"\n\n'
            f"A{quest_name}QuestManager::A{quest_name}QuestManager()\n"
            f"{{\n"
            f"    PrimaryActorTick.bCanEverTick = false;\n"
            f"}}\n"
        )
        return {"header": header_code, "cpp": cpp_code}

    def generate_character(self, character_name: str) -> dict[str, str]:
        """Generates Unreal Engine 5 ACharacter subclass with Combat & Movement scaffolding."""
        header_code = (
            f"#pragma once\n\n"
            f'#include "CoreMinimal.h"\n'
            f'#include "GameFramework/Character.h"\n'
            f'#include "{character_name}Character.generated.h"\n\n'
            f"UCLASS()\n"
            f"class MUMBAIUNDERCOVER_API A{character_name}Character : public ACharacter\n"
            f"{{\n"
            f"    GENERATED_BODY()\n"
            f"public:\n"
            f"    A{character_name}Character();\n"
            f"protected:\n"
            f"    virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;\n"
            f"}};\n"
        )
        cpp_code = (
            f'#include "{character_name}Character.h"\n\n'
            f"A{character_name}Character::A{character_name}Character()\n"
            f"{{\n"
            f"    PrimaryActorTick.bCanEverTick = true;\n"
            f"}}\n\n"
            f"void A{character_name}Character::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)\n"
            f"{{\n"
            f"    Super::SetupPlayerInputComponent(PlayerInputComponent);\n"
            f"}}\n"
        )
        return {"header": header_code, "cpp": cpp_code}

    def generate_automation_test(self, test_name: str) -> str:
        """Generates Unreal Engine C++ Automation Test scaffolding."""
        return (
            f'#include "CoreMinimal.h"\n'
            f'#include "Misc/AutomationTest.h"\n\n'
            f'IMPLEMENT_SIMPLE_AUTOMATION_TEST(F{test_name}Test, "MumbaiUndercover.{test_name}", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)\n\n'
            f"bool F{test_name}Test::RunTest(const FString& Parameters)\n"
            f"{{\n"
            f'    TestTrue(TEXT("Sanity Check"), true);\n'
            f"    return true;\n"
            f"}}\n"
        )

    def execute(self, action: str, **kwargs: Any) -> Any:
        if action == "build":
            return self.build_project(kwargs["uproject_path"], kwargs.get("config", "Development"))
        elif action == "run_tests":
            return self.run_tests(kwargs["uproject_path"], kwargs.get("test_name", "All"))
        elif action == "generate_npc":
            return self.generate_npc(kwargs["npc_name"])
        elif action == "generate_quest":
            return self.generate_quest(kwargs["quest_name"])
        elif action == "generate_character":
            return self.generate_character(kwargs["character_name"])
        elif action == "generate_automation_test":
            return self.generate_automation_test(kwargs["test_name"])
        raise ValueError(f"UnrealTool does not support action: {action}")
