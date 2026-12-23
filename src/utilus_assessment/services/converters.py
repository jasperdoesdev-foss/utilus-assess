"""Conversion of Pydantic models into pandas DataFrames."""
import datetime
import types
import typing
from collections.abc import Sequence

import pandas as pd
import pydantic

_DTYPES: dict[type, str] = {
    datetime.date: "datetime64[ns]",
    datetime.datetime: "datetime64[ns]",
    bool: "boolean",
    int: "Int64",
    float: "Float64",
    str: "string",
}


def _unwrap_optional(annotation: typing.Any) -> typing.Any:
    """Returns the inner type of a `T | None` annotation, or the annotation itself."""
    if typing.get_origin(annotation) in (typing.Union, types.UnionType):
        args = [arg for arg in typing.get_args(annotation) if arg is not type(None)]
        if len(args) == 1:
            return args[0]
    return annotation


def _dtypes_for(model_type: type[pydantic.BaseModel]) -> dict[str, str]:
    """Maps every field of a model to a nullable pandas dtype, in field order."""
    return {
        name: _DTYPES.get(_unwrap_optional(field.annotation), "object")
        for name, field in model_type.model_fields.items()
    }


def to_dataframe(
    models: Sequence[pydantic.BaseModel],
    model_type: type[pydantic.BaseModel] | None = None,
) -> pd.DataFrame:
    """Converts a sequence of one model type into a typed DataFrame.

    Columns follow the model's field order and use nullable dtypes, so optional
    fields become NaT/NA rather than forcing a column to object. An empty
    sequence still yields a correctly typed, empty frame, provided model_type is
    given. Mixed model types are rejected.
    """
    if model_type is None:
        if not models:
            raise ValueError(
                "Cannot infer columns from an empty sequence; pass model_type."
            )
        model_type = type(next(iter(models)))

    unexpected = {type(model) for model in models} - {model_type}
    if unexpected:
        raise ValueError(
            f"Expected only {model_type.__name__} instances, also got: "
            f"{sorted(t.__name__ for t in unexpected)}"
        )

    dtypes = _dtypes_for(model_type)
    frame = pd.DataFrame([model.model_dump() for model in models], columns=list(dtypes))

    for column, dtype in dtypes.items():
        if dtype == "datetime64[ns]":
            frame[column] = pd.to_datetime(frame[column], errors="coerce").astype(dtype)
        else:
            frame[column] = frame[column].astype(dtype)

    return frame
