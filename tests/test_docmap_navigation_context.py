import hashlib
import json
from dataclasses import replace

import pymupdf as fitz
import pytest

from src.contracts.openai import OpenAIResponseResult
from src.contracts.prompt_family_materialization import PromptFamilyReuseResponse
from src.contracts.prompts import PromptLoadRequest
from src.generators.evidence_pack_generator import generate_evidence_packs
from src.orchestrators._report_analysis_orchestrator.methods_batches import (
    execute_methods_batches,
)
from src.services.prompt_service import load_prompt_set
from src.utils.errors import AppError
from tests._test_evidence_pack_generator._shared import (
    FakeAnalysisStore,
    FakeOpenAIClient,
    FakePromptClient,
    _ctx,
    _settings,
    substantive_doc_map,
)


@pytest.fixture
def source_pdf(tmp_path):
    path = tmp_path / "source.pdf"
    document = fitz.open()
    for index in range(3):
        page = document.new_page(width=612, height=792)
        page.insert_text((72, 150), f"Source content {index + 1}")
        if index < 2:
            page.insert_text((72, 770), f"Page {index + 1}")
    document.save(path)
    document.close()
    return path, hashlib.md5(path.read_bytes()).hexdigest()


class RecordingPromptClient(FakePromptClient):
    def __init__(self):
        self.navigation = []
        self.methods_pages = []

    def render_prompt(self, request, ctx):
        if "navigation_pages_json" in request.variables:
            self.navigation.append(
                json.loads(request.variables["navigation_pages_json"])
            )
        if "methods_source_pages_json" in request.variables:
            self.methods_pages.append(
                json.loads(request.variables["methods_source_pages_json"])
            )
        return super().render_prompt(request, ctx)


def test_methods_receive_only_source_bound_native_page_context(tmp_path, source_pdf):
    prompts = RecordingPromptClient()
    identity = "pdf-sha256:" + hashlib.sha256(source_pdf[0].read_bytes()).hexdigest()
    generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map", "methods"]),
        ctx=_ctx(),
        source_pdf_path=str(source_pdf[0]),
        md5=source_pdf[1],
        visual_ambiguity_source_identity=identity,
        source_spans=[
            {"id": "source:page:1", "page": 1, "text": "Survey base N=6000"},
            {"id": "other", "page": 2, "text": "Unbound invented base"},
            {
                "id": "source:page:1:visual:full",
                "page": 1,
                "text": "Left panel N=6000; right panel N=820",
                "source_identity": identity,
                "source_pack": "source_pdf_visual",
                "evidence_kind": "visual_model_transcription",
                "visual_kind": "full_page_reading",
                "verbatim": False,
                "image_sha256": "a" * 64,
            },
        ],
        openai_client=FakeOpenAIClient(substantive_doc_map()),
        prompt_client=prompts,
        analysis_store=FakeAnalysisStore(),
    )
    assert prompts.methods_pages[-1][0]["text_excerpt"] == "Survey base N=6000"
    assert (
        "Left panel N=6000"
        in prompts.methods_pages[-1][0]["provisional_visual_reading"]
    )
    assert "Unbound invented base" not in json.dumps(prompts.methods_pages[-1])


def test_methods_context_changes_reuse_identity_and_legacy_receives_no_pages(
    tmp_path, source_pdf
):
    hashes = []
    prompts = RecordingPromptClient()

    def reuse_reader(request, ctx):
        if ctx.task_id.endswith(":methods"):
            hashes.append(request.relevant_input_hash)
        return PromptFamilyReuseResponse(
            schema_version="1.0", reusable=False, reason="not_found"
        )

    identity = "pdf-sha256:" + hashlib.sha256(source_pdf[0].read_bytes()).hexdigest()
    for text, visual_identity in (
        ("Base 100", identity),
        ("Base 200", identity),
        ("Base 200", ""),
    ):
        generate_evidence_packs(
            report_id="r1",
            report_name="report",
            vector_store_id="vs_1",
            vector_store_content_hash="source-content-v1",
            settings=_settings(tmp_path, evidence_pack_registry=["doc_map", "methods"]),
            ctx=replace(_ctx(), source_identity_id="source:canonical-report"),
            source_pdf_path=str(source_pdf[0]),
            md5=source_pdf[1],
            visual_ambiguity_source_identity=visual_identity,
            source_spans=[{"id": "source:page:1", "page": 1, "text": text}],
            openai_client=FakeOpenAIClient(substantive_doc_map()),
            prompt_client=prompts,
            analysis_store=FakeAnalysisStore(),
            prompt_family_reuse_reader=reuse_reader,
            prompt_family_materializer=lambda request, ctx: None,
        )
    assert len(hashes) == 3
    assert len(set(hashes)) == 3
    assert prompts.methods_pages[-1] == []


def test_methods_preserve_source_note_inside_long_page(tmp_path, source_pdf):
    prompts = RecordingPromptClient()
    generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map", "methods"]),
        ctx=_ctx(),
        source_pdf_path=str(source_pdf[0]),
        md5=source_pdf[1],
        visual_ambiguity_source_identity=(
            "pdf-sha256:" + hashlib.sha256(source_pdf[0].read_bytes()).hexdigest()
        ),
        source_spans=[
            {
                "id": "source:page:1",
                "page": 1,
                "text": "Introduction "
                + " " * 1800
                + "Source: N=6000"
                + " " * 1800
                + "Footer",
            }
        ],
        openai_client=FakeOpenAIClient(substantive_doc_map()),
        prompt_client=prompts,
        analysis_store=FakeAnalysisStore(),
    )
    assert "Source: N=6000" in prompts.methods_pages[-1][0]["text_excerpt"]


@pytest.mark.parametrize("failure", ["none", "batch", "reconciliation"])
@pytest.mark.parametrize("worker_count", [1, 2])
def test_long_methods_context_is_covered_in_source_bound_batches(
    tmp_path, failure, worker_count
):
    pdf = tmp_path / "many-pages.pdf"
    document = fitz.open()
    for _ in range(25):
        document.new_page()
    document.save(pdf)
    document.close()
    identity = "pdf-sha256:" + hashlib.sha256(pdf.read_bytes()).hexdigest()

    class MethodsPrompt(RecordingPromptClient):
        def load_prompt_set(self, request, ctx):
            prompts = super().load_prompt_set(request, ctx)
            if request.namespace == "report_vs/evidence_packs/methods":
                return replace(
                    prompts,
                    user=replace(
                        prompts.user,
                        text=(
                            '{"pages": {{ methods_source_pages_json }}, '
                            '"aggregate": {{ methods_reconciliation_json }}}'
                        ),
                    ),
                )
            return prompts

        def render_prompt(self, request, ctx):
            if "methods_source_pages_json" in request.variables:
                request = replace(
                    request,
                    variables={
                        "methods_reconciliation_json": "null",
                        **request.variables,
                    },
                )
            return super().render_prompt(request, ctx)

    class Model(FakeOpenAIClient):
        def openai_respond_with_vector_store(self, request, ctx):
            if request.artifact_family != "methods":
                return super().openai_respond_with_vector_store(request, ctx)
            inputs = json.loads(request.user_prompt)
            pages = inputs["pages"]
            if (failure == "batch" and pages[0]["physical_page"] == 20) or (
                failure == "reconciliation" and inputs["aggregate"] is not None
            ):
                raise AppError(
                    code="test_provider_failure",
                    message="provider failed",
                    retryable=False,
                )
            parsed = inputs["aggregate"] or {
                "methods": [f"Source page {page['physical_page']}" for page in pages]
            }
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(parsed),
                parsed_json=parsed,
                input_tokens=1,
                output_tokens=1,
                tool_calls=0,
                model=request.model,
            )

    prompts = MethodsPrompt()
    store = FakeAnalysisStore()
    reuse_requests = []
    materializations = []

    def reuse_reader(request, ctx):
        reuse_requests.append(request)
        return PromptFamilyReuseResponse(
            schema_version="1.0", reusable=False, reason="incompatible"
        )

    kwargs = {
        "report_id": "r1",
        "report_name": "report",
        "vector_store_id": "vs_1",
        "settings": replace(
            _settings(
                tmp_path, evidence_pack_registry=["doc_map", "methods", "limitations"]
            ),
            evidence_pack_parallel_workers=worker_count,
        ),
        "ctx": replace(_ctx(), source_identity_id="source:canonical-report"),
        "vector_store_content_hash": "source-content-v1",
        "source_pdf_path": str(pdf),
        "md5": hashlib.md5(pdf.read_bytes()).hexdigest(),
        "visual_ambiguity_source_identity": identity,
        "source_spans": [
            {"id": f"source:page:{page}", "page": page, "text": f"Source page {page}"}
            for page in range(1, 26)
        ],
        "openai_client": Model(substantive_doc_map()),
        "prompt_client": prompts,
        "analysis_store": store,
        "methods_batch_executor": execute_methods_batches,
        "prompt_family_reuse_reader": reuse_reader,
        "prompt_family_materializer": lambda request, ctx: materializations.append(
            request
        ),
    }
    if failure != "none":
        with pytest.raises(AppError):
            generate_evidence_packs(**kwargs)
        assert not [item for item in store.stored if item[1] == "methods"]
        assert not [
            item for item in materializations if item.family_id.endswith("/methods")
        ]
        return
    result = generate_evidence_packs(**kwargs)
    batches = [
        [page["physical_page"] for page in batch] for batch in prompts.methods_pages
    ]
    assert batches[-3:] == [
        list(range(1, 21)),
        list(range(20, 26)),
        list(range(1, 26)),
    ]
    assert result["methods"]["methods"] == [
        f"Source page {page}" for page in range(1, 26)
    ]
    assert len([item for item in store.stored if item[1] == "methods"]) == 1
    requests = [item for item in reuse_requests if item.family_id.endswith("/methods")]
    assert len(requests) == 1
    assert requests[0].processing_version == "report_generation_methods_batched_v2"
    assert requests[0].relevant_input_hash
    retained = [
        item for item in materializations if item.family_id.endswith("/methods")
    ]
    assert len(retained) == 1
    assert retained[0].output_payload["methods"] == result["methods"]["methods"]
    prior_hash = requests[0].relevant_input_hash
    updated_spans = list(kwargs["source_spans"])
    updated_spans[-1] = {**updated_spans[-1], "text": "Changed final page"}
    generate_evidence_packs(**{**kwargs, "source_spans": updated_spans})
    requests = [item for item in reuse_requests if item.family_id.endswith("/methods")]
    assert len(requests) == 2
    assert requests[1].relevant_input_hash != prior_hash
    no_executor = dict(kwargs)
    no_executor.pop("methods_batch_executor")
    no_executor["analysis_store"] = FakeAnalysisStore()
    with pytest.raises(AppError) as exc:
        generate_evidence_packs(**no_executor)
    assert exc.value.code == "methods_batch_orchestrator_missing"
    assert not [
        item for item in no_executor["analysis_store"].stored if item[1] == "methods"
    ]


def test_methods_retain_later_source_bound_visual_context(tmp_path):
    pdf = tmp_path / "many-pages.pdf"
    document = fitz.open()
    for _ in range(25):
        document.new_page()
    document.save(pdf)
    document.close()
    identity = "pdf-sha256:" + hashlib.sha256(pdf.read_bytes()).hexdigest()
    spans = []
    for page in range(1, 26):
        spans.extend(
            [
                {"id": f"source:page:{page}", "page": page, "text": "Native text"},
                {
                    "id": f"source:page:{page}:visual:full",
                    "page": page,
                    "text": f"Page {page} reading " + "x" * 5500,
                    "source_identity": identity,
                    "source_pack": "source_pdf_visual",
                    "evidence_kind": "visual_model_transcription",
                    "visual_kind": "full_page_reading",
                    "verbatim": False,
                    "image_sha256": "a" * 64,
                },
            ]
        )
    prompts = RecordingPromptClient()
    generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map", "methods"]),
        ctx=_ctx(),
        source_pdf_path=str(pdf),
        md5=hashlib.md5(pdf.read_bytes()).hexdigest(),
        visual_ambiguity_source_identity=identity,
        source_spans=spans,
        openai_client=FakeOpenAIClient(substantive_doc_map()),
        prompt_client=prompts,
        analysis_store=FakeAnalysisStore(),
        methods_batch_executor=execute_methods_batches,
    )
    assert prompts.methods_pages[-1][-1]["provisional_visual_reading"].startswith(
        "Page 25 reading"
    )


def test_docmap_prompt_preserves_population_and_measure_for_percentages():
    prompt = load_prompt_set(
        PromptLoadRequest(schema_version="1.0", namespace="report_vs/doc_map"), _ctx()
    )
    text = " ".join(prompt.user.text.lower().split())
    assert "measured population and outcome" in text
    assert "share of respondents" in text
    assert "share of transactions" in text
    assert "same source-supported publisher" in text


def test_docmap_receives_source_pages_as_bounded_navigation_context(
    tmp_path, source_pdf
):
    prompts = RecordingPromptClient()
    source_spans = [
        {"id": "source:page:3", "page": 3, "text": "Last page"},
        {"id": "source:page:1", "page": 1, "text": "A" * 5000},
        {"id": "source:page:1:layout:1", "page": 1, "text": "Derived chart"},
        {"id": "other", "page": 2, "text": "Unbound text"},
    ]
    generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map"]),
        ctx=_ctx(),
        source_pdf_path=str(source_pdf[0]),
        md5=source_pdf[1],
        source_spans=source_spans,
        openai_client=FakeOpenAIClient(substantive_doc_map()),
        prompt_client=prompts,
        analysis_store=FakeAnalysisStore(),
    )

    pages = prompts.navigation[-1]
    assert [page["physical_page"] for page in pages] == [1, 3]
    assert len(pages[0]["text_excerpt"]) < 5000
    assert pages[1]["text_excerpt"] == "Last page"
    assert pages[0]["verified_printed_label"] == "1"
    assert pages[1]["verified_printed_label"] is None
    assert "Derived chart" not in json.dumps(pages)
    assert "Unbound text" not in json.dumps(pages)


def test_docmap_receives_bound_visual_reading_as_provisional_context(
    tmp_path, source_pdf
):
    prompts = RecordingPromptClient()
    source_identity = (
        "pdf-sha256:" + hashlib.sha256(source_pdf[0].read_bytes()).hexdigest()
    )
    visual = {
        "id": "source:page:1:visual:full",
        "page": 1,
        "text": (
            "Model-derived provisional visual transcription; Overall 35%; Country 45%."
        ),
        "source_identity": source_identity,
        "source_pack": "source_pdf_visual",
        "evidence_kind": "visual_model_transcription",
        "visual_kind": "full_page_reading",
        "verbatim": False,
        "image_sha256": "a" * 64,
    }
    generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map"]),
        ctx=_ctx(),
        source_pdf_path=str(source_pdf[0]),
        md5=source_pdf[1],
        source_spans=[
            {"id": "source:page:1", "page": 1, "text": "Native text"},
            visual,
        ],
        visual_ambiguity_source_identity=source_identity,
        openai_client=FakeOpenAIClient(substantive_doc_map()),
        prompt_client=prompts,
        analysis_store=FakeAnalysisStore(),
    )
    page = prompts.navigation[-1][0]
    assert page["text_excerpt"] == "Native text"
    assert "Overall 35%; Country 45%" in page["provisional_visual_reading"]


def test_docmap_excludes_conflicting_or_wrong_source_visual_readings(
    tmp_path, source_pdf
):
    prompts = RecordingPromptClient()
    identity = "pdf-sha256:" + hashlib.sha256(source_pdf[0].read_bytes()).hexdigest()
    base = {
        "id": "source:page:1:visual:full",
        "page": 1,
        "source_identity": identity,
        "source_pack": "source_pdf_visual",
        "evidence_kind": "visual_model_transcription",
        "visual_kind": "full_page_reading",
        "verbatim": False,
        "image_sha256": "a" * 64,
    }
    generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map", "methods"]),
        ctx=_ctx(),
        source_pdf_path=str(source_pdf[0]),
        md5=source_pdf[1],
        source_spans=[
            {"id": "source:page:1", "page": 1, "text": "Native text"},
            {**base, "text": "First visual reading"},
            {**base, "text": "Conflicting visual reading"},
            {
                **base,
                "source_identity": "pdf-sha256:" + "b" * 64,
                "text": "Wrong source",
            },
        ],
        visual_ambiguity_source_identity=identity,
        openai_client=FakeOpenAIClient(substantive_doc_map()),
        prompt_client=prompts,
        analysis_store=FakeAnalysisStore(),
    )
    assert "provisional_visual_reading" not in prompts.navigation[-1][0]
    assert prompts.navigation[-1][0]["visual_reading_status"] == "conflicting"
    assert "provisional_visual_reading" not in prompts.methods_pages[-1][0]
    assert prompts.methods_pages[-1][0]["visual_reading_status"] == "conflicting"


def test_docmap_does_not_truncate_a_long_visual_reading(tmp_path, source_pdf):
    prompts = RecordingPromptClient()
    identity = "pdf-sha256:" + hashlib.sha256(source_pdf[0].read_bytes()).hexdigest()
    generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map"]),
        ctx=_ctx(),
        source_pdf_path=str(source_pdf[0]),
        md5=source_pdf[1],
        source_spans=[
            {"id": "source:page:1", "page": 1, "text": "Native text"},
            {
                "id": "source:page:1:visual:full",
                "page": 1,
                "text": "x" * 6001,
                "source_identity": identity,
                "source_pack": "source_pdf_visual",
                "evidence_kind": "visual_model_transcription",
                "visual_kind": "full_page_reading",
                "verbatim": False,
                "image_sha256": "a" * 64,
            },
        ],
        visual_ambiguity_source_identity=identity,
        openai_client=FakeOpenAIClient(substantive_doc_map()),
        prompt_client=prompts,
        analysis_store=FakeAnalysisStore(),
    )
    assert prompts.navigation[-1][0]["visual_reading_status"] == "omitted_due_to_limit"
    assert "provisional_visual_reading" not in prompts.navigation[-1][0]


def test_changed_navigation_context_cannot_reuse_old_docmap(tmp_path, source_pdf):
    hashes = []

    def reuse_reader(request, ctx):
        hashes.append(request.relevant_input_hash)
        return PromptFamilyReuseResponse(
            schema_version="1.0", reusable=False, reason="not_found"
        )

    for text in ("Original source page", "Changed source page"):
        generate_evidence_packs(
            report_id="r1",
            report_name="report",
            vector_store_id="vs_1",
            vector_store_content_hash="source-content-v1",
            settings=_settings(tmp_path, evidence_pack_registry=["doc_map"]),
            ctx=replace(_ctx(), source_identity_id="source:canonical-report"),
            source_pdf_path=str(source_pdf[0]),
            md5=source_pdf[1],
            source_spans=[{"id": "source:page:1", "page": 1, "text": text}],
            openai_client=FakeOpenAIClient(substantive_doc_map()),
            prompt_client=RecordingPromptClient(),
            analysis_store=FakeAnalysisStore(),
            prompt_family_reuse_reader=reuse_reader,
            prompt_family_materializer=lambda request, ctx: None,
        )

    assert len(hashes) == 2
    assert hashes[0] != hashes[1]


def test_changed_visual_context_cannot_reuse_old_docmap(tmp_path, source_pdf):
    hashes = []
    identity = "pdf-sha256:" + hashlib.sha256(source_pdf[0].read_bytes()).hexdigest()

    def reuse_reader(request, ctx):
        hashes.append(request.relevant_input_hash)
        return PromptFamilyReuseResponse(
            schema_version="1.0", reusable=False, reason="not_found"
        )

    for text in ("Visible overall: 35%", "Visible overall: 45%"):
        generate_evidence_packs(
            report_id="r1",
            report_name="report",
            vector_store_id="vs_1",
            vector_store_content_hash="source-content-v1",
            settings=_settings(tmp_path, evidence_pack_registry=["doc_map"]),
            ctx=replace(_ctx(), source_identity_id="source:canonical-report"),
            source_pdf_path=str(source_pdf[0]),
            md5=source_pdf[1],
            source_spans=[
                {"id": "source:page:1", "page": 1, "text": "Native text"},
                {
                    "id": "source:page:1:visual:full",
                    "page": 1,
                    "text": text,
                    "source_identity": identity,
                    "source_pack": "source_pdf_visual",
                    "evidence_kind": "visual_model_transcription",
                    "visual_kind": "full_page_reading",
                    "verbatim": False,
                    "image_sha256": "a" * 64,
                },
            ],
            visual_ambiguity_source_identity=identity,
            openai_client=FakeOpenAIClient(substantive_doc_map()),
            prompt_client=RecordingPromptClient(),
            analysis_store=FakeAnalysisStore(),
            prompt_family_reuse_reader=reuse_reader,
            prompt_family_materializer=lambda request, ctx: None,
        )
    assert len(hashes) == 2
    assert hashes[0] != hashes[1]


def test_docmap_does_not_use_conflicting_page_representations(tmp_path, source_pdf):
    prompts = RecordingPromptClient()
    generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map"]),
        ctx=_ctx(),
        source_pdf_path=str(source_pdf[0]),
        md5=source_pdf[1],
        source_spans=[
            {"id": "source:page:1", "page": 1, "text": "First representation"},
            {"id": "source:page:1", "page": 1, "text": "Conflicting representation"},
        ],
        openai_client=FakeOpenAIClient(substantive_doc_map()),
        prompt_client=prompts,
        analysis_store=FakeAnalysisStore(),
    )

    assert prompts.navigation[-1] == []


def test_unverified_physical_page_cannot_become_a_printed_label(tmp_path, source_pdf):
    payload = substantive_doc_map()
    payload["sections"][0]["pages"] = [1, 3]
    payload["sections"][0]["physical_pages"] = [3, 9]
    packs = generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map"]),
        ctx=_ctx(),
        source_pdf_path=str(source_pdf[0]),
        md5=source_pdf[1],
        source_spans=[
            {"id": "source:page:1", "page": 1, "text": "Page 1"},
            {"id": "source:page:3", "page": 3, "text": "Unnumbered"},
        ],
        openai_client=FakeOpenAIClient(payload),
        prompt_client=RecordingPromptClient(),
        analysis_store=FakeAnalysisStore(),
    )

    assert packs["doc_map"]["sections"][0]["pages"] == [1]
    assert packs["doc_map"]["sections"][0]["physical_pages"] == [3]


def test_missing_reconciliation_keeps_existing_retrieval_route(tmp_path):
    payload = substantive_doc_map()
    payload["sections"][0]["pages"] = [1, 3]
    payload["sections"][0]["physical_pages"] = [3]
    prompts = RecordingPromptClient()
    packs = generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map"]),
        ctx=_ctx(),
        source_spans=[{"id": "source:page:1", "page": 1, "text": "Page 1"}],
        openai_client=FakeOpenAIClient(payload),
        prompt_client=prompts,
        analysis_store=FakeAnalysisStore(),
    )

    assert prompts.navigation[-1] == []
    assert packs["doc_map"]["sections"][0]["pages"] == [1, 3]
    assert not packs["doc_map"]["sections"][0].get("physical_pages")


def test_reused_docmap_is_rechecked_against_source_pages(tmp_path, source_pdf):
    payload = substantive_doc_map()
    payload["sections"][0]["pages"] = [1, 3]
    payload["sections"][0]["physical_pages"] = [3, 9]

    def reuse_reader(request, ctx):
        return PromptFamilyReuseResponse(
            schema_version="1.0",
            reusable=True,
            reason="reused",
            output_payload=payload,
        )

    class NoProvider(FakeOpenAIClient):
        def openai_respond_with_vector_store(self, req, ctx):
            pytest.fail("A compatible retained DocMap should be reused")

    packs = generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        vector_store_content_hash="source-content-v1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map"]),
        ctx=replace(_ctx(), source_identity_id="source:canonical-report"),
        source_pdf_path=str(source_pdf[0]),
        md5=source_pdf[1],
        source_spans=[
            {"id": "source:page:1", "page": 1, "text": "Page 1"},
            {"id": "source:page:3", "page": 3, "text": "Unnumbered"},
        ],
        openai_client=NoProvider(payload),
        prompt_client=RecordingPromptClient(),
        analysis_store=FakeAnalysisStore(),
        prompt_family_reuse_reader=reuse_reader,
        prompt_family_materializer=lambda request, ctx: None,
    )

    assert packs["doc_map"]["sections"][0]["pages"] == [1]
    assert packs["doc_map"]["sections"][0]["physical_pages"] == [3]


def test_mismatched_pdf_identity_rejects_navigation_context(tmp_path, source_pdf):
    class NoProvider(FakeOpenAIClient):
        def openai_respond_with_vector_store(self, req, ctx):
            pytest.fail("Mismatched PDF identity must fail before provider access")

    with pytest.raises(AppError) as error:
        generate_evidence_packs(
            report_id="r1",
            report_name="report",
            vector_store_id="vs_1",
            settings=_settings(tmp_path, evidence_pack_registry=["doc_map"]),
            ctx=_ctx(),
            source_pdf_path=str(source_pdf[0]),
            md5="0" * 32,
            source_spans=[{"id": "source:page:1", "page": 1, "text": "Page 1"}],
            openai_client=NoProvider(substantive_doc_map()),
            prompt_client=RecordingPromptClient(),
            analysis_store=FakeAnalysisStore(),
        )
    assert error.value.code == "docmap_source_identity_mismatch"


def test_doc_map_section_navigation_distinguishes_contents_and_title_pages() -> None:
    prompt_set = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0", namespace="report_vs/doc_map", force_reload=True
        ),
        _ctx(),
    )
    prompt_text = " ".join(prompt_set.user.text.split())
    assert "exclude generic contents-only pages" in prompt_text
    assert "Include section-specific title or divider pages" in prompt_text
    assert "record the contents page separately in the summary" in prompt_text
    assert "flag conflicts with verified destinations" in prompt_text


def test_methods_prompt_preserves_material_figure_qualifications() -> None:
    prompt_set = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0",
            namespace="report_vs/evidence_packs/methods",
            force_reload=True,
        ),
        _ctx(),
    )
    prompt_text = " ".join(prompt_set.user.text.split())
    assert (
        "comparison periods, measure definitions, and estimation assumptions"
        in prompt_text
    )
    assert "with their source pages" in prompt_text
    assert "generalize an excerpt's missing details to the report" in prompt_text
