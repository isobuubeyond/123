"""Shared exception types."""


class TimecodeError(ValueError):
    """A timecode string could not be parsed."""


class ScriptParseError(ValueError):
    """The clip script is malformed beyond what can be reported as an issue."""


class PremiereXmlError(ValueError):
    """The source Premiere XML could not be read or has no usable file data."""
