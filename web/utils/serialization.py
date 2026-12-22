"""Convert domain objects and persistence rows to serializable dictionaries."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Mapping

from sqlalchemy import inspect as sqlalchemy_inspect


def _serialize(value: Any) -> Any:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Mapping):
        return {key: _serialize(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialize(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError(f"Tipe {type(value).__name__} tidak dapat diserialisasi.")


def model_to_dict(obj: Any) -> Any:
    """Convert a domain object using its public serializer or public attributes."""
    if hasattr(obj, "to_dict"):
        return _serialize(obj.to_dict())
    if hasattr(obj, "__dict__"):
        return _serialize(
            {
                key: value
                for key, value in obj.__dict__.items()
                if not key.startswith("_")
            }
        )
    raise TypeError(f"Objek {type(obj).__name__} tidak memiliki representasi data.")


def dict_to_db_row(data: Mapping[str, Any], prefix: str = "") -> dict[str, Any]:
    """Prepare a mapping for persistence, preserving native date values."""
    result = {}
    for key, value in data.items():
        db_key = f"{prefix}{key}" if prefix else key
        if isinstance(value, Mapping):
            result[db_key] = dict_to_db_row(value)
        elif isinstance(value, list):
            result[db_key] = [_serialize(item) for item in value]
        else:
            result[db_key] = value
    return result


def db_row_to_dict(row: Any) -> dict[str, Any]:
    """Convert a SQLAlchemy mapped row to a dictionary with ISO date values."""
    if row is None:
        return {}
    mapper = sqlalchemy_inspect(row).mapper
    return {
        attribute.key: _serialize(getattr(row, attribute.key))
        for attribute in mapper.column_attrs
    }
