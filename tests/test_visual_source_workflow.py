from __future__ import annotations

import hashlib
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

from src.contracts.drive import DriveFile
from src.contracts.files import (
    PipelineCheckpointReadRequest,
    PipelineCheckpointWriteRequest,
)
from src.contracts.pdf_ocr import PdfOcrChunk, PdfOcrSplitResponse
from src.contracts.run_context import RunContext
from src.generators.verified_claims_canary import VisualAuthorityCanaryConfig
from src.generators.verified_claims_visual_generator import (
    VerifiedClaimsVisualDependencies,
)
from src.services.file_service import (
    hash_file_bundle,
    read_pipeline_checkpoint,
    write_pipeline_checkpoint,
)
from src.services.prompt_service import load_prompt_set, render_prompt
from tests._test_vector_pipeline_wiring._shared import (
    _base_vector_report_dependencies,
    _ingest_settings,
    run_vector_report_generation,
)
from tests._test_verified_claims_visual_generator.cases_01_visual import _settings


def test_verified_source_checkpoint_and_resume_reuse_visual_manifest(tmp_path):
    pdf = tmp_path / "source.pdf"
    pdf.write_bytes(b"test-source")
    identity = "pdf-sha256:" + hashlib.sha256(pdf.read_bytes()).hexdigest()
    context = RunContext("1.0", "run-source", "task-source", "span-source")
    policy_settings = _settings(tmp_path)
    policy_settings.llm_execution_policies[
        "report_vs/validate/visual_source_reading_review"
    ] = policy_settings.llm_execution_policies["report_vs/validate"]
    settings = replace(
        _ingest_settings(tmp_path),
        openai_model="gpt-6-luna",
        openai_models=policy_settings.openai_models,
        llm_routing=policy_settings.llm_routing,
        llm_execution_policies=policy_settings.llm_execution_policies,
        usage_db_path=str(tmp_path / "usage.sqlite"),
        report_worker_limit=1,
    )
    calls = []

    def render(request, _ctx):
        output = Path(request.out_dir) / f"page-{request.page}.png"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(f"full page {request.page}".encode())
        return SimpleNamespace(image_path=str(output))

    def visual_model(request, _ctx):
        calls.append(request.prompt_namespace)
        if request.prompt_namespace.endswith("visual_source_inventory"):
            payload = {"pages": [{"physical_page": 1, "outcome": "chart_or_table"}]}
        elif request.prompt_namespace.endswith("visual_source_reading_review"):
            payload = {"physical_page": 1, "outcome": "unchanged", "changes": []}
        else:
            payload = {
                "status": "read",
                "pages": [
                    {
                        "physical_page": 1,
                        "observations": ["A visible chart."],
                        "uncertainties": [],
                    }
                ],
            }
        return SimpleNamespace(
            parsed_json=payload, request_id="request-1", model=request.model
        )

    visual_deps = VerifiedClaimsVisualDependencies(
        load_prompt_set=load_prompt_set,
        render_prompt=render_prompt,
        render_page_for_crop_refine=render,
        openai_chat_json_with_images=visual_model,
        hash_file_bundle=hash_file_bundle,
        split_pdf_for_ocr=lambda request, _ctx: PdfOcrSplitResponse(
            schema_version="1.0",
            chunks=[
                PdfOcrChunk(
                    chunk_index=1,
                    source_pdf_path=request.source_pdf_path,
                    chunk_pdf_path=request.source_pdf_path,
                    start_page_number=1,
                    end_page_number=1,
                    page_count=1,
                )
            ],
        ),
    )
    canary = VisualAuthorityCanaryConfig(
        source_identity=identity,
        output_dir=str(tmp_path / "visual"),
        dependencies=visual_deps,
    )
    file = DriveFile("1.0", "visual-source-test", "report.pdf", None, "md5")
    dependencies = _base_vector_report_dependencies(tmp_path)
    result = run_vector_report_generation(
        file,
        str(pdf),
        settings,
        md5="md5",
        ctx=context,
        dependencies=dependencies,
        visual_authority_canary=canary,
        stop_after_stage="source_prepared",
    )
    assert result.status == "checkpointed"
    checkpoint = read_pipeline_checkpoint(
        PipelineCheckpointReadRequest(
            schema_version="1.0",
            checkpoint_root=settings.output_dir,
            pipeline_name="report_generation",
            file_id=file.file_id,
            stage_name="source_prepared",
        ),
        context,
    )
    assert checkpoint.found and checkpoint.checkpoint is not None
    assert checkpoint.checkpoint.payload["source"]["visual_manifest"]["page_count"] == 1
    assert len(calls) == 3
    resumed = run_vector_report_generation(
        file,
        str(pdf),
        settings,
        md5="md5",
        ctx=context,
        dependencies=dependencies,
        visual_authority_canary=canary,
        resume_from_stage="source_prepared",
        stop_after_stage="selection_complete",
    )
    assert resumed.status == "checkpointed"
    assert len(calls) == 3
    manifest = checkpoint.checkpoint.payload["source"]["visual_manifest"]
    image_path = Path(manifest["inventories"][0]["image_paths"]["1"])
    image_path.write_bytes(b"changed image")
    rebuilt = run_vector_report_generation(
        file,
        str(pdf),
        settings,
        md5="md5",
        ctx=context,
        dependencies=dependencies,
        visual_authority_canary=canary,
        resume_from_stage="source_prepared",
        stop_after_stage="selection_complete",
    )
    assert rebuilt.status == "checkpointed"
    assert len(calls) == 6
    reused_again = run_vector_report_generation(
        file,
        str(pdf),
        settings,
        md5="md5",
        ctx=context,
        dependencies=dependencies,
        visual_authority_canary=canary,
        resume_from_stage="source_prepared",
        stop_after_stage="selection_complete",
    )
    assert reused_again.status == "checkpointed"
    assert len(calls) == 6
    stale_payload = deepcopy(checkpoint.checkpoint.payload)
    stale_payload["source"]["visual_manifest"]["readings"][0]["prompt_content_hash"] = (
        "f" * 64
    )
    write_pipeline_checkpoint(
        PipelineCheckpointWriteRequest(
            schema_version="1.0",
            checkpoint_root=settings.output_dir,
            checkpoint=replace(checkpoint.checkpoint, payload=stale_payload),
        ),
        context,
    )
    refreshed = run_vector_report_generation(
        file,
        str(pdf),
        settings,
        md5="md5",
        ctx=context,
        dependencies=dependencies,
        visual_authority_canary=canary,
        resume_from_stage="source_prepared",
        stop_after_stage="selection_complete",
    )
    assert refreshed.status == "checkpointed"
    assert len(calls) == 9
    refreshed_again = run_vector_report_generation(
        file,
        str(pdf),
        settings,
        md5="md5",
        ctx=context,
        dependencies=dependencies,
        visual_authority_canary=canary,
        resume_from_stage="source_prepared",
        stop_after_stage="selection_complete",
    )
    assert refreshed_again.status == "checkpointed"
    assert len(calls) == 9
