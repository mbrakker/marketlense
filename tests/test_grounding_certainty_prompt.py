from src.contracts.prompts import PromptLoadRequest
from src.contracts.run_context import RunContext
from src.services.prompt_service import load_prompt_set


def test_grounding_distinguishes_safer_hedging_from_unsupported_certainty():
    prompt = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0", namespace="report_vs/validate/grounding"
        ),
        RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s"),
    )
    text = " ".join(prompt.system.text.lower().split())
    assert "weaker uncertainty" in text
    assert "unsupported certainty upgrades" in text
    assert "material proposition" in text
