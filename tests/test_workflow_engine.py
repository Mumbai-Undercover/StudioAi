"""
Tests for Executable Workflow Engine.
"""

from packages.application.workflow_engine import WorkflowEngine
from packages.domain.models import Artifact, Feature, Task


def test_workflow_engine_execution():
    engine = WorkflowEngine()
    feature = Feature(name="DialogueSystem")

    def mock_step(f: Feature, task: Task) -> Artifact:
        return Artifact(
            feature_id=f.id,
            name="Dialogue_Spec",
            artifact_type="RFC",
            filepath="docs/Dialogue.md",
        )

    engine.register_step("design_dialogue", mock_step)
    executed = engine.execute_feature_workflow(feature, ["design_dialogue"])

    assert len(executed.tasks) == 1
    assert len(executed.artifacts) == 1
    assert executed.artifacts[0].name == "Dialogue_Spec"
