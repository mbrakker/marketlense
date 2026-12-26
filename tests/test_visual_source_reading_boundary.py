from __future__ import annotations

import hashlib
from types import SimpleNamespace

import pytest

from src.contracts.run_context import RunContext
from src.contracts.verified_claims import VisualSourceReadingRequest
from src.generators.verified_claims_visual_generator import (
    inventory_visual_source_pages,
    read_visual_source_pages,
)
from src.services.prompt_service import load_prompt_set, render_prompt
from src.utils.errors import AppError
from tests._test_verified_claims_visual_generator.cases_01_visual import _settings


def _ctx() -> RunContext:
    return RunContext(schema_version="1.0", run_id="run", task_id="read", span_id="s")


def test_source_reading_boundary_preserves_page_binding_and_uncertainty(tmp_path):
    calls = []

    def call(request, _ctx):
        calls.append(request)
        return SimpleNamespace(
            parsed_json={
                "status": "read",
                "pages": [
                    {
                        "physical_page": 2,
                        "observations": ["Visible 42%."],
                        "uncertainties": ["The series legend is missing."],
                    }
                ],
            },
            request_id="request-1",
            model=request.model,
        )

    dependencies = SimpleNamespace(
        load_prompt_set=load_prompt_set,
        render_prompt=render_prompt,
        openai_chat_json_with_images=call,
        render_page_for_crop_refine=lambda request, _ctx: SimpleNamespace(
            image_path=f"page-{request.page + 1}.png"
        ),
        hash_file_bundle=lambda request, _ctx: SimpleNamespace(
            file_sha256={
                path: ("a" if path == "source.pdf" else "b") * 64
                for path in request.paths
            }
        ),
        run_budget=None,
    )
    request = VisualSourceReadingRequest(
        schema_version="1.0",
        source_identity="pdf-sha256:" + "a" * 64,
        report_name="report",
        pdf_path="source.pdf",
        output_dir=str(tmp_path),
        physical_pages=[2],
        native_page_text={"2": "Extracted page-two hint"},
        page_pdf_path="page-2.pdf",
        page_pdf_sha256="b" * 64,
    )
    response = read_visual_source_pages(
        request, _settings(tmp_path), _ctx(), dependencies
    )
    assert response.source_reading["source_identity"] == request.source_identity
    assert response.source_reading["pages"][0]["uncertainties"] == [
        "The series legend is missing."
    ]
    assert calls[0].image_paths == [str(tmp_path / "page-2.png")]
    assert calls[0].pdf_context_path == "page-2.pdf"
    assert response.page_pdf_sha256 == "b" * 64
    assert response.image_sha256 == {"2": "b" * 64}
    assert calls[0].response_cache_enabled is False
    assert "Extracted page-two hint" in calls[0].user_prompt
    assert "untrusted" in calls[0].user_prompt.lower()
    assert response.native_page_text_sha256 == {
        "2": hashlib.sha256(b"Extracted page-two hint").hexdigest()
    }


def test_source_reading_rejects_mismatched_page_pdf_before_model_call(tmp_path):
    calls = []
    dependencies = SimpleNamespace(
        load_prompt_set=load_prompt_set,
        render_prompt=render_prompt,
        openai_chat_json_with_images=lambda *args: calls.append(args),
        render_page_for_crop_refine=lambda request, _ctx: SimpleNamespace(
            image_path=f"page-{request.page + 1}.png"
        ),
        hash_file_bundle=lambda request, _ctx: SimpleNamespace(
            file_sha256={
                path: ("a" if path == "source.pdf" else "b") * 64
                for path in request.paths
            }
        ),
        run_budget=None,
    )
    request = VisualSourceReadingRequest(
        schema_version="1.0",
        source_identity="pdf-sha256:" + "a" * 64,
        report_name="report",
        pdf_path="source.pdf",
        output_dir=str(tmp_path),
        physical_pages=[2],
        page_pdf_path="other-page.pdf",
        page_pdf_sha256="c" * 64,
    )
    with pytest.raises(AppError) as error:
        read_visual_source_pages(request, _settings(tmp_path), _ctx(), dependencies)
    assert error.value.code == "visual_source_page_pdf_hash_mismatch"
    assert calls == []


def test_source_reading_rejects_pdf_from_a_different_physical_page(tmp_path):
    calls = []
    dependencies = SimpleNamespace(
        load_prompt_set=load_prompt_set,
        render_prompt=render_prompt,
        openai_chat_json_with_images=lambda *args: calls.append(args),
        render_page_for_crop_refine=lambda request, _ctx: SimpleNamespace(
            image_path=f"page-{request.page + 1}.png"
        ),
        hash_file_bundle=lambda request, _ctx: SimpleNamespace(
            file_sha256={
                path: (
                    "a"
                    if path == "source.pdf"
                    else "d"
                    if "page-pdf-check" in path
                    else "b"
                )
                * 64
                for path in request.paths
            }
        ),
        run_budget=None,
    )
    request = VisualSourceReadingRequest(
        schema_version="1.0",
        source_identity="pdf-sha256:" + "a" * 64,
        report_name="report",
        pdf_path="source.pdf",
        output_dir=str(tmp_path),
        physical_pages=[2],
        page_pdf_path="other-page.pdf",
        page_pdf_sha256="b" * 64,
    )
    with pytest.raises(AppError) as error:
        read_visual_source_pages(request, _settings(tmp_path), _ctx(), dependencies)
    assert error.value.code == "visual_source_page_pdf_image_mismatch"
    assert calls == []


def test_source_reading_boundary_rejects_missing_identity_before_provider(tmp_path):
    dependencies = SimpleNamespace(
        load_prompt_set=load_prompt_set,
        render_prompt=render_prompt,
        openai_chat_json_with_images=lambda *_: pytest.fail("unexpected provider call"),
        run_budget=None,
    )
    request = VisualSourceReadingRequest(
        schema_version="1.0",
        source_identity="",
        report_name="report",
        pdf_path="source.pdf",
        output_dir=str(tmp_path),
        physical_pages=[2],
    )
    with pytest.raises(AppError):
        read_visual_source_pages(request, _settings(tmp_path), _ctx(), dependencies)


def test_source_reading_rejects_native_text_for_an_unrequested_page(tmp_path):
    request = VisualSourceReadingRequest(
        schema_version="1.0",
        source_identity="pdf-sha256:" + "a" * 64,
        report_name="report",
        pdf_path="source.pdf",
        output_dir=str(tmp_path),
        physical_pages=[2],
        native_page_text={"3": "Text from a different page"},
    )
    dependencies = SimpleNamespace(
        openai_chat_json_with_images=lambda *_: pytest.fail("unexpected provider call")
    )
    with pytest.raises(AppError, match="source"):
        read_visual_source_pages(request, _settings(tmp_path), _ctx(), dependencies)


def test_source_reading_boundary_rejects_wrong_pdf_before_render_or_provider(tmp_path):
    dependencies = SimpleNamespace(
        hash_file_bundle=lambda request, _ctx: SimpleNamespace(
            file_sha256=dict.fromkeys(request.paths, "b" * 64)
        ),
        render_page_for_crop_refine=lambda *_: pytest.fail("unexpected render"),
        openai_chat_json_with_images=lambda *_: pytest.fail("unexpected provider call"),
    )
    request = VisualSourceReadingRequest(
        schema_version="1.0",
        source_identity="pdf-sha256:" + "a" * 64,
        report_name="report",
        pdf_path="source.pdf",
        output_dir=str(tmp_path),
        physical_pages=[2],
    )
    with pytest.raises(AppError, match="does not match"):
        read_visual_source_pages(request, _settings(tmp_path), _ctx(), dependencies)


def test_source_reading_boundary_excludes_wrong_page_response(tmp_path):
    dependencies = SimpleNamespace(
        load_prompt_set=load_prompt_set,
        render_prompt=render_prompt,
        openai_chat_json_with_images=lambda request, _ctx: SimpleNamespace(
            parsed_json={
                "status": "read",
                "pages": [
                    {
                        "physical_page": 3,
                        "observations": ["Visible text."],
                        "uncertainties": [],
                    }
                ],
            },
            request_id="request-1",
            model=request.model,
        ),
        render_page_for_crop_refine=lambda request, _ctx: SimpleNamespace(
            image_path=f"page-{request.page + 1}.png"
        ),
        hash_file_bundle=lambda request, _ctx: SimpleNamespace(
            file_sha256={
                path: ("a" if path == "source.pdf" else "b") * 64
                for path in request.paths
            }
        ),
        run_budget=None,
    )
    request = VisualSourceReadingRequest(
        schema_version="1.0",
        source_identity="pdf-sha256:" + "a" * 64,
        report_name="report",
        pdf_path="source.pdf",
        output_dir=str(tmp_path),
        physical_pages=[2],
    )
    response = read_visual_source_pages(
        request, _settings(tmp_path), _ctx(), dependencies
    )
    assert response.source_reading == {}


def test_source_reading_boundary_rejects_reused_image_for_distinct_pages(tmp_path):
    dependencies = SimpleNamespace(
        hash_file_bundle=lambda request, _ctx: SimpleNamespace(
            file_sha256=dict.fromkeys(request.paths, "a" * 64)
        ),
        render_page_for_crop_refine=lambda *_: SimpleNamespace(image_path="same.png"),
        openai_chat_json_with_images=lambda *_: pytest.fail("unexpected provider call"),
    )
    request = VisualSourceReadingRequest(
        schema_version="1.0",
        source_identity="pdf-sha256:" + "a" * 64,
        report_name="report",
        pdf_path="source.pdf",
        output_dir=str(tmp_path),
        physical_pages=[2, 3],
    )
    with pytest.raises(AppError, match="same rendered image"):
        read_visual_source_pages(request, _settings(tmp_path), _ctx(), dependencies)


@pytest.mark.parametrize("render_path, image_hash", [("", "b" * 64), ("page.png", "")])
def test_source_reading_boundary_rejects_unbound_image(
    tmp_path, render_path, image_hash
):
    dependencies = SimpleNamespace(
        hash_file_bundle=lambda request, _ctx: SimpleNamespace(
            file_sha256={
                path: "a" * 64 if path == "source.pdf" else image_hash
                for path in request.paths
            }
        ),
        render_page_for_crop_refine=lambda *_: SimpleNamespace(image_path=render_path),
        openai_chat_json_with_images=lambda *_: pytest.fail("unexpected provider call"),
    )
    request = VisualSourceReadingRequest(
        schema_version="1.0",
        source_identity="pdf-sha256:" + "a" * 64,
        report_name="report",
        pdf_path="source.pdf",
        output_dir=str(tmp_path),
        physical_pages=[2],
    )
    with pytest.raises(AppError):
        read_visual_source_pages(request, _settings(tmp_path), _ctx(), dependencies)


def test_visual_page_inventory_preserves_unresolved_pages(tmp_path):
    calls = []

    def call(request, _ctx):
        calls.append(request)
        return SimpleNamespace(
            parsed_json={
                "pages": [
                    {"physical_page": 1, "outcome": "no_chart_or_table"},
                    {"physical_page": 2, "outcome": "chart_or_table"},
                    {"physical_page": 3, "outcome": "unresolved"},
                ]
            },
            request_id="inventory-1",
            model=request.model,
        )

    dependencies = SimpleNamespace(
        load_prompt_set=load_prompt_set,
        render_prompt=render_prompt,
        openai_chat_json_with_images=call,
        render_page_for_crop_refine=lambda request, _ctx: SimpleNamespace(
            image_path=f"page-{request.page + 1}.png"
        ),
        hash_file_bundle=lambda request, _ctx: SimpleNamespace(
            file_sha256={
                path: ("a" if path == "source.pdf" else "b") * 64
                for path in request.paths
            }
        ),
        run_budget=None,
    )
    request = VisualSourceReadingRequest(
        schema_version="1.0",
        source_identity="pdf-sha256:" + "a" * 64,
        report_name="report",
        pdf_path="source.pdf",
        output_dir=str(tmp_path),
        physical_pages=[1, 2, 3],
    )
    result = inventory_visual_source_pages(
        request, _settings(tmp_path), _ctx(), dependencies
    )
    assert result.outcomes == {
        "1": "no_chart_or_table",
        "2": "chart_or_table",
        "3": "unresolved",
    }
    assert result.request_id == "inventory-1"
    assert len(calls) == 1
    assert calls[0].response_cache_enabled is False


@pytest.mark.parametrize(
    "rows",
    [
        [{"physical_page": 1, "outcome": "chart_or_table"}],
        [
            {"physical_page": 1, "outcome": "chart_or_table"},
            {"physical_page": 1, "outcome": "no_chart_or_table"},
        ],
        [
            {"physical_page": 1, "outcome": "chart_or_table"},
            {"physical_page": 2, "outcome": "unknown"},
        ],
        [
            {"physical_page": 1, "outcome": "chart_or_table"},
            {"physical_page": 2, "outcome": []},
        ],
    ],
)
def test_visual_page_inventory_fails_closed_on_incomplete_response(tmp_path, rows):
    dependencies = SimpleNamespace(
        load_prompt_set=load_prompt_set,
        render_prompt=render_prompt,
        openai_chat_json_with_images=lambda request, _ctx: SimpleNamespace(
            parsed_json={"pages": rows}, request_id="inventory-1", model=request.model
        ),
        render_page_for_crop_refine=lambda request, _ctx: SimpleNamespace(
            image_path=f"page-{request.page + 1}.png"
        ),
        hash_file_bundle=lambda request, _ctx: SimpleNamespace(
            file_sha256={
                path: ("a" if path == "source.pdf" else "b") * 64
                for path in request.paths
            }
        ),
        run_budget=None,
    )
    request = VisualSourceReadingRequest(
        schema_version="1.0",
        source_identity="pdf-sha256:" + "a" * 64,
        report_name="report",
        pdf_path="source.pdf",
        output_dir=str(tmp_path),
        physical_pages=[1, 2],
    )
    with pytest.raises(AppError, match="inventory"):
        inventory_visual_source_pages(
            request, _settings(tmp_path), _ctx(), dependencies
        )
