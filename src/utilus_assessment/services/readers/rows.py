"""Helpers for turning raw csv rows into model input."""


def blanks_to_none(row: dict) -> dict:
    """Replaces empty (or whitespace only) csv fields with None.

    csv readers yield "" for a field that was left empty, which Pydantic rejects
    for optional fields: an open ended subscription (no end_date) or a customer
    without a country would be discarded as invalid. An empty field means "no
    value", so it is passed to the models as None.
    """
    return {
        key: None if isinstance(value, str) and not value.strip() else value
        for key, value in row.items()
    }
