"""Select DocMap navigation targets for subsequent methodology retrieval."""

import json
from collections.abc import Mapping, Sequence
from typing import Any

from src.contracts.docmap_scope_selection import DocMapScopeSelection
from src.contracts.docpacks import DocMapSection
from src.contracts.run_budget import RunBudget
from src.generators.prompt_preparation import prepare_prompt_bundle
from src.generators.structured_output_execution import invoke_structured_output_model
from src.services import prompt_service
from src.utils.errors import AppError
from src.utils.model_client_contract import require_injected_model_client

_NAMESPACE = "report_vs/doc_map/scope_selector"
_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"section_ids": {"type": "array", "items": {"type": "string"}}},
    "required": ["section_ids"],
    "additionalProperties": False,
}


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON property")
        result[key] = value
    return result


def select_scope_sections(
    sections: Sequence[DocMapSection],
    settings: Any,
    ctx: Any,
    *,
    openai_client: Any,
    run_budget: RunBudget | None = None,
    candidate_claims: Sequence[Mapping[str, Any]] = (),
) -> DocMapScopeSelection:
    """Return at most two existing section IDs as retrieval hints, never evidence."""
    ids = [section.id for section in sections]
    if any(not isinstance(value, str) or not value.strip() for value in ids) or len(
        set(ids)
    ) != len(ids):
        raise AppError(
            code="docmap_scope_input_invalid",
            message="DocMap section IDs must be unique and nonempty",
            retryable=False,
        )
    candidates = [
        {
            "id": str(item.get("id") or "").strip(),
            "text": str(item.get("text") or "").strip(),
        }
        for item in candidate_claims
    ]
    candidate_ids = [item["id"] for item in candidates]
    if any(not item["id"] or not item["text"] for item in candidates) or len(
        set(candidate_ids)
    ) != len(candidate_ids):
        raise AppError(
            code="docmap_scope_input_invalid",
            message="Candidate IDs and claims must be unique and nonempty",
            retryable=False,
        )
    schema = _SCHEMA
    if candidates:
        schema = {
            **_SCHEMA,
            "properties": {
                **_SCHEMA["properties"],
                "candidate_sections": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "candidate_id": {"type": "string"},
                            "section_ids": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                        },
                        "required": ["candidate_id", "section_ids"],
                        "additionalProperties": False,
                    },
                },
            },
            "required": ["section_ids", "candidate_sections"],
        }
    client = require_injected_model_client(openai_client, scope="docmap_scope_selector")
    bundle = prepare_prompt_bundle(
        namespace=_NAMESPACE,
        settings=settings,
        ctx=ctx,
        prompt_client=prompt_service,
        user_variables={
            "sections_json": json.dumps(
                [
                    {"id": section.id, "title": section.title, "pages": section.pages}
                    for section in sections
                ],
                ensure_ascii=False,
            ),
            "candidates_json": json.dumps(candidates, ensure_ascii=False)
            if candidates
            else "",
        },
        output_contract_schema_version="docmap_scope_selection:1.1"
        if candidates
        else "docmap_scope_selection:1.0",
        validator_version="docmap_scope_selection:1.1"
        if candidates
        else "docmap_scope_selection:1.0",
    )
    result = invoke_structured_output_model(
        openai_client=client,
        prompt_bundle=bundle,
        settings=settings,
        ctx=ctx,
        vector_store_id=None,
        report_id="",
        artifact_family="docmap_scope_selection",
        stage="docmap_scope_selection",
        publisher_name="",
        report_name="",
        source_url="",
        output_schema=schema,
        output_schema_identity="docmap_scope_selection_v2"
        if candidates
        else "docmap_scope_selection_v1",
        repair_attempt=0,
        run_budget=run_budget,
    )
    status = str(result.provider_status or "").strip().lower()
    finish = str(result.finish_reason or "").strip().lower()
    if (
        result.refusal
        or result.incomplete_reason
        or status not in {"", "completed"}
        or finish not in {"", "stop"}
    ):
        raise AppError(
            code="docmap_scope_provider_incomplete",
            message="Provider did not complete the navigation selection",
            retryable=False,
        )
    try:
        payload = json.loads(result.text, object_pairs_hook=_unique_object)
    except (TypeError, ValueError) as exc:
        raise AppError(
            code="docmap_scope_output_invalid",
            message="Invalid navigation selection output",
            retryable=False,
        ) from exc
    selected = payload.get("section_ids") if isinstance(payload, dict) else None
    if (
        not isinstance(payload, dict)
        or set(payload)
        != ({"section_ids", "candidate_sections"} if candidates else {"section_ids"})
        or not isinstance(selected, list)
        or len(selected) > 2
        or any(not isinstance(item, str) or item not in ids for item in selected)
        or len(set(selected)) != len(selected)
    ):
        raise AppError(
            code="docmap_scope_output_invalid",
            message="Invalid navigation selection output",
            retryable=False,
        )
    candidate_sections: dict[str, tuple[str, ...]] = {}
    rows = payload.get("candidate_sections", [])
    if not isinstance(rows, list) or len(rows) > len(candidate_ids):
        raise AppError(
            code="docmap_scope_output_invalid",
            message="Invalid candidate navigation",
            retryable=False,
        )
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"candidate_id", "section_ids"}:
            raise AppError(
                code="docmap_scope_output_invalid",
                message="Invalid candidate navigation",
                retryable=False,
            )
        candidate_id = row.get("candidate_id")
        related = row.get("section_ids")
        if (
            not isinstance(candidate_id, str)
            or candidate_id not in candidate_ids
            or candidate_id in candidate_sections
            or not isinstance(related, list)
            or len(related) > 2
            or any(not isinstance(item, str) or item not in ids for item in related)
            or len(set(related)) != len(related)
        ):
            raise AppError(
                code="docmap_scope_output_invalid",
                message="Invalid candidate navigation",
                retryable=False,
            )
        candidate_sections[candidate_id] = tuple(related)
    return DocMapScopeSelection(
        section_ids=tuple(selected),
        candidate_sections=candidate_sections,
        schema_version="1.1" if candidates else "1.0",
    )
