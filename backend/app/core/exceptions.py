class QueryEngineError(Exception):
    """A safe, user-facing query-engine failure."""


class InvalidUploadError(QueryEngineError):
    pass


class DatasetNotFoundError(QueryEngineError):
    pass


class QueryValidationError(QueryEngineError):
    pass


class AmbiguousColumnError(QueryEngineError):
    def __init__(self, phrase: str, candidates: list[str]):
        self.phrase = phrase
        self.candidates = candidates
        super().__init__(f"I found multiple possible columns for '{phrase}': {', '.join(candidates)}.")


class UnsupportedQueryError(QueryEngineError):
    pass

