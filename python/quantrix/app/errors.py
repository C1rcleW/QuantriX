"""Transport-agnostic application errors raised by services.

The HTTP layer maps these to status codes; services never import FastAPI.
"""


class AppError(Exception):
    """Base class for domain-level application errors."""


class DatasetNotFound(AppError):
    """Requested dataset id does not exist in the session."""


class VariableNotFound(AppError):
    """Requested variable name does not exist in the dataset."""


class UnsupportedFormat(AppError):
    """Uploaded file extension has no registered reader."""


class ImportFailed(AppError):
    """Uploaded file could not be parsed into a dataset."""


class InvalidRequest(AppError):
    """Request failed a domain validation rule."""


class AnalysisBlocked(AppError):
    """Safety net errors prevent executing the requested analysis."""


class AnalysisFailed(AppError):
    """Statistical method reported a validation/execution error."""


class AnalysisInternalError(AppError):
    """Statistical method raised an unexpected internal exception."""


class UnsupportedLanguage(AppError):
    """Exporter language is not known."""
