import hashlib
import json
from pathlib import Path

import pytest
import yaml

from scripts.quality.ias_live_canary_runner import prepare_isolated_canary_run
from scripts.quality.run_frozen_reliability_cohort import run_frozen_reliability_cohort
from src.contracts.config import ConfigLoadRequest
from src.services.config_service import load_settings, new_runtime_context


def test_luna_only_canary_isolated_config_excludes_expensive_models(tmp_path: Path):
    run = prepare_isolated_canary_run(runs_root=tmp_path, luna_only=True)
    config = yaml.safe_load(run.config_path.read_text(encoding="utf-8"))
    for namespace in (
        "report_vs/artifacts/insight_analysis",
        "report_vs/validate/grounding/verified",
    ):
        assert config["openai_models"][namespace] == "gpt-6-luna"
        assert config["llm_execution_policies"][namespace]["model"] == "gpt-6-luna"
        assert (
            config["llm_execution_policies"][namespace]["pricing_key"] == "gpt-6-luna"
        )
    rendered = yaml.safe_dump(config).lower()
    assert "gpt-6-astra" not in rendered
    assert "gpt-6-sol" not in rendered
    settings = load_settings(
        ConfigLoadRequest(schema_version="1.0", path=str(run.config_path)),
        new_runtime_context(task_id="test-luna-only"),
    )
    for namespace in (
        "report_vs/artifacts/insight_analysis",
        "report_vs/validate/grounding/verified",
    ):
        assert settings.llm_execution_policies[namespace]["model"] == "gpt-6-luna"


def test_luna_only_canary_disallows_publication(tmp_path: Path):
    with pytest.raises(ValueError):
        prepare_isolated_canary_run(
            runs_root=tmp_path,
            luna_only=True,
            publish_to_wordpress_staging=True,
            staging_hostname="marketlense.medianewsonline.com",
        )


@pytest.mark.parametrize("shared_batch", [False, True])
def test_frozen_runner_forwards_luna_only(tmp_path: Path, shared_batch: bool):
    members = []
    for index in range(5):
        source = tmp_path / f"source-{index}.pdf"
        content = f"source-{index}".encode()
        source.write_bytes(content)
        members.append(
            {
                "source_path": source.name,
                "content_md5": hashlib.md5(content, usedforsecurity=False).hexdigest(),
                "source_domain": "example.test",
                "report_name": f"Report {index}",
                "landing_page_url": "https://example.test/report",
                "source_page_url": "https://example.test/report",
                "publisher_name": "Publisher",
                "downloaded_at_utc": "2026-01-01T00:00:00Z",
            }
        )
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"members": members}), encoding="utf-8")
    report_id = f"cohort-{members[0]['content_md5'][:20]}"
    observed = []

    def run_once(**kwargs):
        observed.append(kwargs)
        return {
            "git_sha": "a" * 40,
            "run_directory": str(kwargs["runs_root"]),
            "reports": [{"report_id": report_id}],
            "cohort_metrics": {},
        }

    run_frozen_reliability_cohort(
        sources_manifest=manifest,
        sources_root=tmp_path,
        runs_root=tmp_path / "runs",
        report_ids=(report_id,),
        shared_batch=shared_batch,
        luna_only=True,
        run_cohort_once=run_once,
    )
    assert len(observed) == 1
    assert observed[0]["luna_only"] is True
