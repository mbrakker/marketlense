"""Versioned retained report publication surfaces."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ReportPublicationPackage:
    """References to immutable HTML, readiness and their generation-bound manifest."""

    schema_version: str = field(metadata={"doc": "Publication package schema version."})
    html_path: str = field(metadata={"doc": "Path to the immutable report HTML."})
    readiness_path: str = field(metadata={"doc": "Path to the readiness snapshot."})
    manifest_path: str = field(metadata={"doc": "Path to the package manifest."})
    generation: str = field(metadata={"doc": "Bound analysis generation identity."})
    checksum: str = field(metadata={"doc": "Checksum of the publication package."})


@dataclass(frozen=True)
class VerifiedReportPublicationPackage:
    """Verified readiness and immutable bundle-relative asset SHA-256 values."""

    schema_version: str = field(metadata={"doc": "Verified package schema version."})
    readiness_path: str = field(metadata={"doc": "Verified readiness snapshot path."})
    asset_hashes: tuple[tuple[str, str], ...] = field(
        metadata={"doc": "Bundle-relative asset paths and approved SHA-256 digests."}
    )
    prepared_assets: tuple[tuple[str, str, str, str], ...] = field(
        metadata={"doc": "Source path, prepared path, upload filename and MIME type."}
    )
    asset_contents: tuple[tuple[str, bytes], ...] = field(
        metadata={"doc": "Verified bundle-relative asset paths and snapshot bytes."}
    )
    html_bytes: bytes = field(metadata={"doc": "Verified immutable HTML bytes."})
    readiness_bytes: bytes = field(
        metadata={"doc": "Verified immutable readiness snapshot bytes."}
    )
