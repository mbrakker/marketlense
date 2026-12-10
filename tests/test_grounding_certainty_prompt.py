from src.contracts.prompts import PromptLoadRequest, PromptRenderRequest
from src.contracts.run_context import RunContext
from src.services.prompt_service import load_prompt_set, render_prompt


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


def test_verified_grounding_renders_scope_and_shared_source_references():
    ctx = RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s")
    prompt = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0", namespace="report_vs/validate/grounding"
        ),
        ctx,
    )

    def render(mode):
        return render_prompt(
            PromptRenderRequest(
                schema_version="1.0",
                template=prompt.system,
                variables={"authority_policy": "authority", "verified_mode": mode},
            ),
            ctx,
        ).text

    verified = " ".join(render("true").lower().split())
    legacy = " ".join(render("").lower().split())
    assert "scope of every negation" in verified
    assert "each listed source reference" in verified
    assert "scope of every negation" not in legacy


def test_verified_grounding_distinguishes_survey_population_from_item_base():
    ctx = RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s")
    prompt = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0", namespace="report_vs/validate/grounding"
        ),
        ctx,
    )

    def render(verified_mode):
        return " ".join(
            render_prompt(
                PromptRenderRequest(
                    schema_version="1.0",
                    template=prompt.system,
                    variables={
                        "authority_policy": "authority",
                        "verified_mode": verified_mode,
                    },
                ),
                ctx,
            )
            .text.lower()
            .split()
        )

    verified = render(True)
    legacy = render(False)
    assert (
        "a general description of the surveyed population is not automatically"
        in verified
    )
    assert "reject any specific item base, subgroup, number, category" in verified
    assert (
        "a general description of the surveyed population is not automatically"
        not in legacy
    )


def test_verified_grounding_assesses_source_conflicts_by_materiality():
    ctx = RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s")
    prompt = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0", namespace="report_vs/validate/grounding"
        ),
        ctx,
    )
    rendered = render_prompt(
        PromptRenderRequest(
            schema_version="1.0",
            template=prompt.system,
            variables={"authority_policy": "authority", "verified_mode": True},
        ),
        ctx,
    ).text
    text = " ".join(rendered.lower().split())
    assert "a small boundary wording difference" in text
    assert "reject material conflicts, substantive cohort changes" in text
