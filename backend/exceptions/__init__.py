"""Custom exceptions, so the API can turn each kind of failure into a clear HTTP answer.

ConfigurationError -> 503  (a setting is missing, e.g. no GOOGLE_API_KEY, no index ID)
IngestionError     -> 422  (the file could not be read or indexed)
"""


class ZenithError(Exception):
    """Group application errors so one except ZenithError block can catch them."""

    # Inheriting from Python's Exception gives us a way to store a message.
    # The two classes below inherit that behavior through ZenithError.


class ConfigurationError(ZenithError):
    """Signal that a required setting is missing or the chosen mode cannot start."""

    # Example usage: raise ConfigurationError("GOOGLE_API_KEY is missing")


class IngestionError(ZenithError):
    """Signal a failure to read a document, split it into pieces, or index it."""

    # Catch IngestionError specifically to handle document failures separately.
