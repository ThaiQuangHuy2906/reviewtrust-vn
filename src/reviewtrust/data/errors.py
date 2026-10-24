"""Error types of the data pipeline. Each carries a stable code so callers never parse messages."""

from __future__ import annotations


class DataPipelineError(Exception):
    """Base class; ``code`` is a short machine-readable identifier."""

    code = "DATA_ERROR"


class DataIntegrityError(DataPipelineError):
    """A file or manifest does not match its recorded SHA-256 or schema. Never fix by editing the expected
    hash."""

    code = "DATA_INTEGRITY"


class SchemaError(DataPipelineError):
    """A record misses required fields, has unknown fields or values outside the label space."""

    code = "SCHEMA"


class FrozenArtifactError(DataPipelineError):
    """An attempt to overwrite a frozen artifact (manifest, collected dataset) with different content."""

    code = "FROZEN_ARTIFACT"


class AnnotationError(DataPipelineError):
    """An annotation record is invalid: bad label, span outside the text, offset mismatch, missing field."""

    code = "ANNOTATION"


class CollectionStopped(DataPipelineError):
    """The collector stopped by rule (HTTP 403/429, robots disallow, request budget); nothing is retried."""

    code = "COLLECTION_STOPPED"
