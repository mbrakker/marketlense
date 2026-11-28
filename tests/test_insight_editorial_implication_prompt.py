from src.contracts.prompts import PromptLoadRequest
from src.contracts.run_context import RunContext
from src.services.prompt_service import load_prompt_set


def test_insight_prompt_separates_conditional_analysis_from_source_claims():
    prompt = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0", namespace="report_vs/artifacts/insights_final"
        ),
        RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s"),
    )
    text = " ".join(prompt.user.text.lower().split())
    assert "analyst-authored conditional interpretation" in text
    assert "distinct decision" in text
    assert "unsupported empirical" in text
