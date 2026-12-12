"""Navigation-only result for locating possible report-wide methodology."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DocMapScopeSelection:
    section_ids: tuple[str, ...] = field(
        metadata={
            "doc": (
                "Existing DocMap section IDs for navigation only; "
                "not evidence or physical pages."
            )
        }
    )
    candidate_sections: dict[str, tuple[str, ...]] = field(
        default_factory=dict,
        metadata={"doc": "Candidate IDs mapped to navigation-only DocMap section IDs."},
    )
    schema_version: str = field(
        default="1.0", metadata={"doc": "Selection contract version."}
    )
