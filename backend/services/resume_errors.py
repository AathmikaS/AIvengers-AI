"""Domain errors for resume upload and extraction."""


class ResumeInputError(Exception):
    """The uploaded resume is invalid or cannot be analyzed."""


class ScannedPdfError(ResumeInputError):
    """The PDF contains no extractable text and needs OCR."""
