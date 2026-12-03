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
    schema_version: str = field(
        default="1.0", metadata={"doc": "Selection contract version."}
    )
