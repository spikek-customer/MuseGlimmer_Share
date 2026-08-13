"""Domain-specific errors with user-presentable meanings."""


class LocalAIToolError(Exception):
    """Base class for controlled application failures."""


class ValidationError(LocalAIToolError, ValueError):
    """Input failed a strict allow-list validation."""


class UnsafePathError(ValidationError):
    """A path escaped its approved root or crossed a symbolic link."""


class ApprovalError(LocalAIToolError, PermissionError):
    """A persistent or destructive action lacked exact approval."""


class IntegrityError(LocalAIToolError, ValueError):
    """Content changed since it was inspected or its digest did not match."""


class ManifestError(LocalAIToolError):
    """The ownership manifest was missing, malformed, or unsupported."""


class ProcessOwnershipError(LocalAIToolError):
    """A process could not be proven to be owned by this tool."""


class ExternalCommandError(LocalAIToolError):
    """A child command returned a non-zero status."""
