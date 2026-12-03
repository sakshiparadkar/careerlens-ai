"""Errors whose message is safe and helpful to show directly to the user."""


class CareerLensError(Exception):
    """A user-facing problem (bad PDF, empty job description, missing API key, ...)."""
