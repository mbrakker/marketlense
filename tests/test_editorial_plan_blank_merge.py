import json

import pytest

from src.contracts.openai import OpenAIResponseResult
from src.generators._artifact_generator.rendering import render_artifact_json_model
from src.generators.artifact_normalization import normalize_artifact_editorial_plan
from src.utils.structured_output import StructuredOutputFailure
from tests._test_artifact_generator._shared import FakePromptClient, _ctx, _settings


def test_optional_empty_merge_group_does_not_trigger_plan_recovery(tmp_path):
    class Provider:
        def __init__(self):
            self.calls = 0

        def openai_chat_json(self, request, ctx):
            self.calls += 1

            def theme(name, n):
                return {
                    "theme": name,
                    "priority": n,
                    "evidence_ids": [f"f{n}"],
                    "required_evidence_ids": [f"f{n}"],
                    "alternative_evidence_groups": [],
                    "merge_group": "",
                }

            payload = {
                "editorial_plan": {
                    "report_thesis": "A grounded thesis.",
                    "themes": [theme("one", 1), theme("two", 2)],
                }
            }
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                model=request.model,
            )

    client = Provider()
    result = render_artifact_json_model(
        namespace="report_vs/artifacts/editorial_plan",
        variables={"doc_map_json": "{}"},
        settings=_settings(tmp_path),
        ctx=_ctx(),
        openai_client=client,
        prompt_client=FakePromptClient(),
        allow_vector_store=False,
        vector_store_id=None,
        payload_validator=lambda payload: normalize_artifact_editorial_plan(
            payload["editorial_plan"]
        ),
    )
    assert client.calls == 1
    assert len(result["editorial_plan"]["themes"]) == 2
    assert all(
        "merge_group" not in theme for theme in result["editorial_plan"]["themes"]
    )


def test_invalid_fact_partition_remains_rejected(tmp_path):
    class Provider:
        def openai_chat_json(self, request, ctx):
            def theme(name, n):
                return {
                    "theme": name,
                    "priority": n,
                    "evidence_ids": [f"f{n}"],
                    "required_evidence_ids": [f"f{n}", "other"],
                    "alternative_evidence_groups": [],
                }

            payload = {
                "editorial_plan": {
                    "report_thesis": "A grounded thesis.",
                    "themes": [theme("one", 1), theme("two", 2)],
                }
            }
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                model=request.model,
            )

    with pytest.raises(StructuredOutputFailure):
        render_artifact_json_model(
            namespace="report_vs/artifacts/editorial_plan",
            variables={"doc_map_json": "{}"},
            settings=_settings(tmp_path),
            ctx=_ctx(),
            openai_client=Provider(),
            prompt_client=FakePromptClient(),
            allow_vector_store=False,
            vector_store_id=None,
            payload_validator=lambda payload: normalize_artifact_editorial_plan(
                payload["editorial_plan"]
            ),
        )


def test_nonempty_merge_groups_survive_unchanged(tmp_path):
    class Provider:
        def openai_chat_json(self, request, ctx):
            themes = [
                {
                    "theme": name,
                    "priority": n,
                    "evidence_ids": [f"f{n}"],
                    "required_evidence_ids": [f"f{n}"],
                    "alternative_evidence_groups": [],
                    "merge_group": "shared",
                }
                for n, name in enumerate(("one", "two"), start=1)
            ]
            payload = {
                "editorial_plan": {
                    "report_thesis": "A grounded thesis.",
                    "themes": themes,
                }
            }
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                model=request.model,
            )

    result = render_artifact_json_model(
        namespace="report_vs/artifacts/editorial_plan",
        variables={"doc_map_json": "{}"},
        settings=_settings(tmp_path),
        ctx=_ctx(),
        openai_client=Provider(),
        prompt_client=FakePromptClient(),
        allow_vector_store=False,
        vector_store_id=None,
        payload_validator=lambda payload: normalize_artifact_editorial_plan(
            payload["editorial_plan"]
        ),
    )
    assert [theme["merge_group"] for theme in result["editorial_plan"]["themes"]] == [
        "shared",
        "shared",
    ]


def test_nonstring_merge_group_is_rejected(tmp_path):
    class Provider:
        def openai_chat_json(self, request, ctx):
            themes = [
                {
                    "theme": name,
                    "priority": n,
                    "evidence_ids": [f"f{n}"],
                    "merge_group": None,
                }
                for n, name in enumerate(("one", "two"), start=1)
            ]
            payload = {
                "editorial_plan": {
                    "report_thesis": "A grounded thesis.",
                    "themes": themes,
                }
            }
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                model=request.model,
            )

    with pytest.raises(StructuredOutputFailure):
        render_artifact_json_model(
            namespace="report_vs/artifacts/editorial_plan",
            variables={"doc_map_json": "{}"},
            settings=_settings(tmp_path),
            ctx=_ctx(),
            openai_client=Provider(),
            prompt_client=FakePromptClient(),
            allow_vector_store=False,
            vector_store_id=None,
        )
