"""Helpers for interpreting Pydantic validation errors raised while reading."""
import pydantic


def fields_with_errors(error: pydantic.ValidationError) -> set[str]:
    """Returns the names of the model fields the validation error complains about."""
    return {
        str(location)
        for detail in error.errors()
        for location in detail["loc"]
    }
