# ruff: noqa: F401,F403,F405
from __future__ import annotations

from pathlib import Path as _SplitPath

__file__ = str(
    _SplitPath(__file__).resolve().parent.parent / "test_artifact_generator.py"
)

import json
import logging
import re
import threading
import time
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.contracts.config import AppSettings
from src.contracts.openai import OpenAIResponseResult
from src.contracts.prompts import (
    PromptDependency,
    PromptDependencyManifest,
    PromptSet,
    PromptTemplate,
)
from src.contracts.run_context import RunContext
from src.contracts.schema_validation import SchemaValidateRequest
from src.contracts.soft_copy_claim_provenance import (
    SOFT_COPY_PROMPT_FAMILY_MATERIALIZATION_SCHEMA_VERSION,
    SoftCopyPromptFamilyMaterialization,
)
from src.generators._artifact_generator.family_policy import (
    build_artifact_family_status,
)
from src.generators.artifact_generator import (
    _load_cached_artifacts,
    assemble_artifacts_payload,
    build_chart_insight_cards,
    build_executive_advisory_artifacts,
    build_key_figures,
    build_topic_briefs,
    build_topics_covered,
    derive_metric_spine_from_insights,
    generate_artifacts,
)
from src.generators.artifact_normalization import normalize_artifact_quotes
from src.services.schema_validator_service import validate_schema
from src.utils.errors import AppError
from src.utils.slugify import slugify


def _cover_semantics():
    return {
        "evidence_shape": "trend",
        "direction": "rising",
        "geography_scope": "global",
        "evidence_density": "metric_rich",
        "domain_layer": "grid",
        "selection_reason": "Rising time-series evidence dominates the report.",
    }


def _cover_semantics_response():
    return {"cover_semantics": _cover_semantics()}


def _declared_soft_copy_bindings(summary, expert_comment, linkedin_post):
    """Provide explicit model-declared bindings for direct assembly fixtures."""
    public_by_family = {
        "summary": " ".join(
            str((summary or {}).get(key) or "").strip()
            for key in ("tldr", "card_tldr_compact", "executive_summary")
            if str((summary or {}).get(key) or "").strip()
        ),
        "expert_comment": str(expert_comment or "").strip(),
        "linkedin_post": str(linkedin_post or "").strip(),
    }
    return {
        family: [
            {
                "claim": " ".join(sentence.split()),
                "classification": "interpretive",
                "evidence_ids": [],
            }
            for sentence in re.split(r"(?<=[.!?])\s+", text)
            if " ".join(sentence.split())
        ]
        for family, text in public_by_family.items()
    }


def _retained_soft_copy_family_output(namespace, public_output):
    artifact_family = namespace.rsplit("/", 1)[-1]
    bindings = _declared_soft_copy_bindings(
        public_output if artifact_family == "summary" else {},
        public_output if artifact_family == "expert_comment" else "",
        public_output if artifact_family == "linkedin_post" else "",
    )
    return SoftCopyPromptFamilyMaterialization(
        schema_version=SOFT_COPY_PROMPT_FAMILY_MATERIALIZATION_SCHEMA_VERSION,
        public_output=public_output,
        claim_provenance=bindings[artifact_family],
        producing_prompt_identity={"namespace": namespace},
        generation_attempt=1,
    ).to_payload()


class FakePromptClient:
    def load_prompt_set(self, request, ctx):
        tmpl = PromptTemplate(
            schema_version="1.0",
            path=f"{request.namespace}/system",
            text="system",
            sha256="s",
        )
        user = PromptTemplate(
            schema_version="1.0",
            path=f"{request.namespace}/user",
            text="user",
            sha256="u",
        )
        manifest = PromptDependencyManifest(
            schema_version="1.0",
            namespace=request.namespace,
            system_root=PromptDependency(
                schema_version="1.0",
                path=f"prompts/{request.namespace}/system.yaml",
                sha256="s",
                kind="system_root",
            ),
            user_root=PromptDependency(
                schema_version="1.0",
                path=f"prompts/{request.namespace}/user.yaml",
                sha256="u",
                kind="user_root",
            ),
            prompt_content_hash="a" * 64,
        )
        return PromptSet(
            schema_version="1.0",
            system=tmpl,
            user=user,
            dependency_manifest=manifest,
            prompt_content_hash=manifest.prompt_content_hash,
        )

    def render_prompt(self, request, ctx):
        if request.template.path == "report_vs/artifacts/insight_analysis/user":
            return SimpleNamespace(
                text=request.variables["insight_analysis_input_json"]
            )
        return SimpleNamespace(text=request.template.text)


class CapturingPromptClient(FakePromptClient):
    def __init__(self):
        self.render_calls = []

    def render_prompt(self, request, ctx):
        self.render_calls.append(
            {"path": request.template.path, "variables": dict(request.variables)}
        )
        return super().render_prompt(request, ctx)

    def variables_for_namespace(self, namespace):
        for call in self.render_calls:
            if call["path"] == f"{namespace}/system":
                return call["variables"]
        return {}


class FakeOpenAI:
    def __init__(
        self,
        responses,
        *,
        sleep_seconds=0.0,
        prerequisites=None,
        input_tokens=0,
        output_tokens=0,
    ):
        self.responses = responses if isinstance(responses, dict) else list(responses)
        self.sleep_seconds = float(sleep_seconds)
        self.prerequisites = prerequisites or {}
        self.input_tokens = int(input_tokens)
        self.output_tokens = int(output_tokens)
        self.requests = []
        self._events = {}
        self._lock = threading.Lock()
        self._in_flight = 0
        self.max_in_flight = 0

    def _step(self, ctx):
        task_id = getattr(ctx, "task_id", "")
        return task_id.rsplit(":", 1)[-1] if ":" in task_id else task_id

    def _next(self, step, ctx=None):
        if isinstance(self.responses, dict):
            if step == "cover_semantics" and step not in self.responses:
                return _cover_semantics_response()
            if step == "editorial_plan" and step not in self.responses:
                return {"editorial_plan": _default_editorial_plan()}
            response = self.responses.get(step, {})
            if isinstance(response, list):
                response = response.pop(0) if response else {}
            if (
                step == "editorial_plan"
                and ctx is not None
                and ":verified:" in str(getattr(ctx, "task_id", ""))
            ):
                response = self._verified_plan_response(response)
            return response
        if step == "editorial_plan":
            return {"editorial_plan": _default_editorial_plan()}
        if not self.responses:
            return {}
        return self.responses.pop(0)

    def _verified_plan_response(self, response):
        """Adapt legacy plan fixtures to the verified planner's ID contract."""
        payload = deepcopy(response)
        plan = payload.get("editorial_plan") if isinstance(payload, dict) else None
        themes = plan.get("themes") if isinstance(plan, dict) else None
        if not isinstance(themes, list):
            return payload
        candidates_payload = self.responses.get("insights_candidates", [])
        if isinstance(candidates_payload, list):
            candidates_payload = next(
                (
                    item.get("insights_candidates")
                    for item in candidates_payload
                    if isinstance(item, dict)
                ),
                [],
            )
        candidates = (
            candidates_payload.get("insights_candidates")
            if isinstance(candidates_payload, dict)
            else candidates_payload
        )
        by_evidence = {
            str(candidate.get("evidence_id")): str(candidate.get("id"))
            for candidate in candidates or []
            if isinstance(candidate, dict)
            and candidate.get("evidence_id")
            and candidate.get("id")
        }
        by_id = {
            str(candidate.get("id")): str(candidate.get("id"))
            for candidate in candidates or []
            if isinstance(candidate, dict) and candidate.get("id")
        }
        for theme in themes:
            if not isinstance(theme, dict):
                continue
            evidence_ids = theme.get("evidence_ids")
            if not isinstance(evidence_ids, list):
                continue
            verified_ids = [
                (
                    str(evidence_id)
                    if str(evidence_id).startswith("verified-fact:")
                    else (
                        "verified-fact:"
                        f"{by_evidence.get(str(evidence_id), evidence_id)}"
                    )
                )
                for evidence_id in evidence_ids
            ]
            theme["evidence_ids"] = verified_ids
            theme.setdefault("importance", "essential")
            theme.setdefault(
                "coverage_obligation",
                f"Develop the {theme.get('theme', 'planned')} proposition.",
            )
            theme.setdefault(
                "feasible_candidate_ids",
                [
                    candidate_id
                    for evidence_id in verified_ids
                    if (
                        candidate_id := by_id.get(
                            str(evidence_id).removeprefix("verified-fact:")
                        )
                    )
                ],
            )
        plan.setdefault("material_limitation_evidence_ids", [])
        return payload

    def _mark_started(self):
        with self._lock:
            self._in_flight += 1
            if self._in_flight > self.max_in_flight:
                self.max_in_flight = self._in_flight

    def _mark_completed(self, step):
        with self._lock:
            self._in_flight = max(0, self._in_flight - 1)
            event = self._events.get(step)
            if event is None:
                event = threading.Event()
                self._events[step] = event
            event.set()

    def _check_dependencies(self, step):
        for dep in self.prerequisites.get(step, []):
            event = self._events.get(dep)
            if event is None:
                event = threading.Event()
                self._events[dep] = event
            if not event.is_set():
                raise AssertionError(f"{step} called before dependency {dep}")

    def _payload_for_step(self, step, ctx=None):
        self._check_dependencies(step)
        self._mark_started()
        try:
            if self.sleep_seconds > 0:
                time.sleep(self.sleep_seconds)
            payload = self._next(step, ctx)
            if step == "editorial_theme_coverage":
                payload = self._complete_legacy_theme_coverage_contract(payload)
            return self._complete_soft_copy_contract(step, payload)
        finally:
            self._mark_completed(step)

    @staticmethod
    def _complete_legacy_theme_coverage_contract(payload):
        """Translate retained pre-contract fixtures without hiding malformed cases."""

        if not isinstance(payload, dict) or not isinstance(
            payload.get("theme_coverage"), list
        ):
            return payload
        assessments = payload["theme_coverage"]
        has_legacy_controls = "recovery_action" in payload or any(
            isinstance(item, dict) and "resolution" in item for item in assessments
        )
        if not has_legacy_controls:
            return payload
        translated = deepcopy(payload)
        translated["theme_coverage"] = []
        for raw_item in assessments:
            if not isinstance(raw_item, dict):
                translated["theme_coverage"].append(raw_item)
                continue
            item = dict(raw_item)
            resolution = str(item.pop("resolution", "")).strip().casefold()
            if resolution == "omitted" and item.get("status") == "uncovered":
                item["status"] = "redundant_optional"
            translated["theme_coverage"].append(item)
        translated.pop("recovery_action", None)
        translated.setdefault("material_gaps", [])
        translated.setdefault("original_essential_obligation_assessments", [])
        return translated

    @staticmethod
    def _complete_soft_copy_contract(step, payload):
        """Mirror the provider's required private bindings for artifact soft-copy."""
        root_key = {
            "summary": "summary",
            "expert_comment": "expert_comment",
            "linkedin_post": "linkedin_post",
        }.get(step)
        if (
            not root_key
            or not isinstance(payload, dict)
            or "claim_provenance" in payload
        ):
            return payload
        public_output = payload.get(root_key)
        if root_key == "summary" and isinstance(public_output, dict):
            text = " ".join(
                str(public_output.get(key) or "").strip()
                for key in ("tldr", "card_tldr_compact", "executive_summary")
                if str(public_output.get(key) or "").strip()
            )
        else:
            text = str(public_output or "").strip()
        claims = [
            {
                "claim": " ".join(sentence.split()),
                "classification": "interpretive",
                "evidence_ids": [],
            }
            for sentence in re.split(r"(?<=[.!?])\s+", text)
            if " ".join(sentence.split())
        ]
        return {**payload, "claim_provenance": claims}

    def openai_chat_json(self, req, ctx):
        step = self._step(ctx)
        self.requests.append(("chat", req, step))
        if (
            step == "focused_insight_analysis"
            and isinstance(self.responses, dict)
            and step not in self.responses
        ):
            insight = json.loads(req.user_prompt)
            payload = {
                "insight_analysis": {
                    "id": insight["id"],
                    "so_what": "A supported commercial implication.",
                    "now_what": "Test a specific decision.",
                }
            }
        else:
            payload = self._payload_for_step(step, ctx)
        return OpenAIResponseResult(
            schema_version="1.0",
            text="{}",
            parsed_json=payload,
            input_tokens=self.input_tokens,
            output_tokens=self.output_tokens,
            tool_calls=0,
            model=req.model,
        )

    def openai_respond_with_vector_store(self, req, ctx):
        step = self._step(ctx)
        self.requests.append(("vector", req.vector_store_id, step))
        payload = self._payload_for_step(step, ctx)
        return OpenAIResponseResult(
            schema_version="1.0",
            text="{}",
            parsed_json=payload,
            input_tokens=self.input_tokens,
            output_tokens=self.output_tokens,
            tool_calls=0,
            model=req.model,
        )


class FakeAnalysisStore:
    def __init__(self):
        self.stored = []

    def store_pack(
        self, output_dir, report_id, pack_name, payload, ctx, report_slug=None
    ):
        slug = slugify(report_slug or report_id)
        path = Path(output_dir) / slug / "report_analysis" / f"{pack_name}.json"
        self.stored.append((output_dir, report_id, pack_name, payload))
        return str(path)


def _settings(
    tmp_path,
    *,
    artifacts_use_vector_store: bool = False,
    validation_grounding_use_vector_store: bool = False,
):
    return AppSettings(
        schema_version="1.0",
        google_sa_path="sa.json",
        gdrive_folder_id="folder",
        openai_api_key="key",
        openai_model="gpt-4.1-mini",
        batch_limit=1,
        output_dir=str(tmp_path),
        cache_dir=str(tmp_path / "cache"),
        state_db=str(tmp_path / "state.sqlite"),
        reports_db=str(tmp_path / "reports.sqlite"),
        publisher_profiles_path=str(tmp_path / "publisher-profiles.json"),
        category_mapping_path="cats.yaml",
        cover_style_path=str(
            Path(__file__).resolve().parents[1] / "src" / "config" / "cover-styles.yaml"
        ),
        ingest_lock_path=str(tmp_path / "lock"),
        temperature=0.1,
        ingest_lock_ttl_seconds=1.0,
        openai_seed=None,
        pdf_text_max_pages=1,
        pdf_text_max_chars=1000,
        rank_model="",
        rank_temperature=0.1,
        rank_seed=None,
        openai_timeout_seconds=5.0,
        rank_timeout_seconds=5.0,
        contents_max_pages=1,
        contents_min_headings=1,
        contents_keywords=["contents"],
        contents_preview_dpi=72,
        artifact_parallel_workers=4,
        artifact_global_max_in_flight=4,
        artifact_global_min_interval_ms=0,
        vector_store_keep=True,
        artifacts_use_vector_store=artifacts_use_vector_store,
        validation_grounding_use_vector_store=validation_grounding_use_vector_store,
        cost_ledger_path=str(tmp_path / "cost-ledger.jsonl"),
        cost_daily_path=str(tmp_path / "cost-daily.json"),
        model_pricing={
            "gpt-4.1-mini": {
                "input_tokens_per_1k_usd": 0.003,
                "output_tokens_per_1k_usd": 0.006,
                "tool_call_usd": 0.0,
            }
        },
        llm_execution_policies={
            "report_vs": {
                "model": "gpt-4.1-mini",
                "temperature": 0.1,
                "timeout_seconds": 5.0,
            }
        },
    )


def _ctx():
    return RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s")


def _doc_map():
    return {
        "doc_id": "r1",
        "title": "Report",
        "sections": [{"id": "s1", "title": "Intro"}],
    }


def _evidence_packs():
    return {
        "findings": {
            "findings": [
                {
                    "id": "f1",
                    "text": "Revenue up 10%",
                    "evidence": "Revenue +10% YoY",
                    "pages": [2],
                },
                {
                    "id": "f2",
                    "text": "Margin pressure in EU",
                    "evidence": "Margin declined",
                    "pages": [3],
                },
                {
                    "id": "f3",
                    "text": "Retention stabilizing",
                    "evidence": "Retention improved",
                    "pages": [4],
                },
                {
                    "id": "f4",
                    "text": "APAC demand up",
                    "evidence": "APAC growth accelerated",
                    "pages": [5],
                },
                {
                    "id": "f5",
                    "text": "Ad spend efficiency up",
                    "evidence": "CPA improved",
                    "pages": [6],
                },
            ]
        },
        "quote_candidates": {
            "quote_candidates": [
                {
                    "id": "q1",
                    "text": "We are expanding rapidly",
                    "source": "CEO",
                    "page": 3,
                }
            ]
        },
    }


def _default_editorial_plan():
    return {
        "report_thesis": "The report's retained evidence changes the planning outlook.",
        "themes": [
            {
                "theme": f"Evidence theme {index}",
                "priority": index,
                "evidence_ids": [f"f{index}"],
            }
            for index in range(1, 6)
        ],
    }


def _candidate_recovery_responses():
    """Return a valid recovery sequence for an evidence-backed empty roster."""

    return [
        {"insights_candidates": []},
        {
            "insights_candidates": [
                {
                    "id": "candidate-f1",
                    "text": "Revenue growth is a planning signal.",
                    "evidence_id": "f1",
                    "evidence": "Revenue +10% YoY",
                    "metric": {},
                    "pages": [2],
                }
            ]
        },
    ]


def _low_text_status():
    path = Path(__file__).parent / "fixtures" / "low_text_status.json"
    return json.loads(path.read_text(encoding="utf-8"))


__all__ = [
    name
    for name in globals()
    if name
    not in {
        "__name__",
        "__annotations__",
        "__doc__",
        "__spec__",
        "__file__",
        "__package__",
        "__loader__",
        "__cached__",
        "__builtins__",
        "_SplitPath",
    }
]
