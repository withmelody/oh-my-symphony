from dataclasses import replace
from pathlib import Path

import pytest

from symphony.errors import ConfigValidationError
from symphony.orchestrator.helpers import _config_for_issue_agent
from symphony.trackers.file import issue_from_file
from symphony.workflow import build_service_config, load_workflow


@pytest.fixture
def config(tmp_path):
    template = (Path(__file__).resolve().parents[1] / "src/symphony/templates/project/WORKFLOW.md").read_text()
    workflow = tmp_path / "WORKFLOW.md"
    workflow.write_text(template.replace("__PROJECT_ID__", "demo").replace("__PORT__", "9898").replace("__HOST__", "127.0.0.1"))
    return build_service_config(load_workflow(workflow))


def ticket(tmp_path, fields):
    path = tmp_path / "DEMO-1.md"
    path.write_text(f"---\nid: DEMO-1\ntitle: Test\nstate: Todo\n{fields}\n---\n")
    return issue_from_file(path)


@pytest.mark.parametrize("fields,model,effort", [
    ("", "gpt-6.2-sol", "medium"),
    ("task_type: docs", "gpt-6.2-sol", "low"),
    ("task_type: implementation", "gpt-6.2-sol", "medium"),
    ("task_type: verification", "gpt-6.2-sol", "high"),
    ("task_type: investigation", "gpt-6.3-astra", "medium"),
    ("task_type: complex-debugging", "gpt-6.3-astra", "high"),
    ("task_type: investigation\nmodel: gpt-6.2-sol\nreasoning_effort: ultra", "gpt-6.2-sol", "ultra"),
])
def test_profiles(config, tmp_path, fields, model, effort):
    result = _config_for_issue_agent(config, ticket(tmp_path, fields))
    assert (result.codex.model, result.codex.reasoning_effort) == (model, effort)
    assert (config.codex.model, config.codex.reasoning_effort) == ("gpt-6.2-sol", "medium")


def test_opt_out_and_invalid(config, tmp_path):
    issue = ticket(tmp_path, "task_type: investigation\nreasoning_effort: max")
    with pytest.raises(ConfigValidationError):
        _config_for_issue_agent(config, issue)
    with pytest.raises(ConfigValidationError):
        _config_for_issue_agent(config, replace(issue, task_type="typo"))
    disabled = replace(config, codex=replace(config.codex, routing="disabled"))
    assert _config_for_issue_agent(disabled, issue) is disabled
    other = _config_for_issue_agent(config, replace(issue, agent_kind="claude"))
    assert other.codex is config.codex
