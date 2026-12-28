from typing import Annotated

import pytest
from pydantic import Field, ValidationError

from tools.schema import build_model


def search(query: str, limit: int = 10) -> None:
    pass


def test_model_is_named_after_function() -> None:
    assert build_model(search).__name__ == "search"


def test_fields_match_parameters() -> None:
    model = build_model(search)

    assert list(model.model_fields) == ["query", "limit"]
    assert model.model_fields["query"].annotation is str
    assert model.model_fields["limit"].annotation is int


def test_parameter_without_default_is_required() -> None:
    with pytest.raises(ValidationError, match="query"):
        build_model(search).model_validate({})


def test_default_is_used_when_argument_is_omitted() -> None:
    args = build_model(search).model_validate({"query": "cats"})

    assert args.model_dump() == {"query": "cats", "limit": 10}


def test_wrong_type_is_not_coerced() -> None:
    with pytest.raises(ValidationError, match="limit"):
        build_model(search).model_validate({"query": "cats", "limit": "5"})


def test_unknown_argument_is_rejected() -> None:
    with pytest.raises(ValidationError, match="extra_forbidden"):
        build_model(search).model_validate({"query": "cats", "page": 2})


def test_annotated_metadata_is_preserved() -> None:
    def fetch(count: Annotated[int, Field(ge=1, description="How many")]) -> None:
        pass

    model = build_model(fetch)

    assert model.model_json_schema()["properties"]["count"]["description"] == "How many"
    with pytest.raises(ValidationError, match="greater_than_equal"):
        model.model_validate({"count": 0})


def test_string_annotation_is_resolved() -> None:
    def echo(times: "int") -> None:
        pass

    assert build_model(echo).model_fields["times"].annotation is int


def test_missing_type_hint_raises() -> None:
    def broken(query) -> None:  # type: ignore[no-untyped-def]
        pass

    with pytest.raises(TypeError, match="broken.*query"):
        build_model(broken)


def test_function_without_parameters_accepts_only_empty_input() -> None:
    def ping() -> None:
        pass

    model = build_model(ping)

    assert model.model_validate({}).model_dump() == {}
    with pytest.raises(ValidationError):
        model.model_validate({"x": 1})
