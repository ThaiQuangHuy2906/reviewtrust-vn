"""Errors that do not reveal private text or product identifiers."""


class DataError(ValueError):
    """A private data operation failed validation."""


class DataIntegrityError(DataError):
    """An input does not match its recorded fingerprint."""


class SchemaError(DataError):
    """An input does not satisfy the annotation schema."""


class FrozenArtifactError(DataError):
    """An operation would replace an existing private artifact."""
