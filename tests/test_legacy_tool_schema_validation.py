from unittest.mock import Mock

import pytest

from youtube_mcp.fake_provider import FakeProvider
from youtube_mcp.tools import ToolRegistry


@pytest.fixture
def registry():
    return ToolRegistry(provider=FakeProvider())


def test_missing_required_property_is_rejected(registry):
    handler = Mock(return_value={})
    registry._handle_get_video_details = handler

    response = registry.dispatch("get_video_details", {})

    assert response.ok is False
    assert response.error["code"] == "VALIDATION_ERROR"
    assert response.error["details"]["field"] == "video"
    assert response.error["details"]["validator"] == "required"
    handler.assert_not_called()


def test_incorrect_argument_type_is_rejected(registry):
    handler = Mock(return_value={})
    registry._handle_get_video_details = handler

    response = registry.dispatch(
        "get_video_details",
        {"video": 123},
    )

    assert response.ok is False
    assert response.error["code"] == "VALIDATION_ERROR"
    assert response.error["details"]["field"] == "video"
    assert response.error["details"]["validator"] == "type"
    handler.assert_not_called()


def test_invalid_enum_value_is_rejected(registry):
    definitions = registry.get_tool_definitions()

    enum_tool = None
    enum_property = None
    enum_schema = None

    for definition in definitions:
        schema = definition["inputSchema"]

        for property_name, property_schema in schema.get(
            "properties", {}
        ).items():
            if "enum" in property_schema:
                enum_tool = definition["name"]
                enum_property = property_name
                enum_schema = schema
                break

        if enum_tool is not None:
            break

    assert enum_tool is not None, "No enum property found in tool schemas"

    arguments = {}

    for required_property in enum_schema.get("required", []):
        property_schema = enum_schema["properties"][required_property]

        if "enum" in property_schema:
            arguments[required_property] = property_schema["enum"][0]
        else:
            property_type = property_schema.get("type")

            if property_type == "string":
                arguments[required_property] = "test"
            elif property_type == "integer":
                arguments[required_property] = 1
            elif property_type == "number":
                arguments[required_property] = 1.0
            elif property_type == "boolean":
                arguments[required_property] = True
            elif property_type == "array":
                arguments[required_property] = []
            elif property_type == "object":
                arguments[required_property] = {}
            else:
                pytest.fail(
                    f"Unsupported required property type: {property_type}"
                )

    if enum_property not in arguments:
        arguments[enum_property] = enum_schema["properties"][
            enum_property
        ]["enum"][0]

    invalid_value = "__invalid_enum_value__"

    while invalid_value in enum_schema["properties"][enum_property]["enum"]:
        invalid_value += "_"

    arguments[enum_property] = invalid_value

    handler = Mock(return_value={})
    setattr(registry, f"_handle_{enum_tool}", handler)

    response = registry.dispatch(enum_tool, arguments)

    assert response.ok is False
    assert response.error["code"] == "VALIDATION_ERROR"
    assert response.error["details"]["field"] == enum_property
    assert response.error["details"]["validator"] == "enum"
    handler.assert_not_called()


def test_unexpected_property_is_rejected(registry):
    handler = Mock(return_value={})
    registry._handle_get_video_details = handler

    response = registry.dispatch(
        "get_video_details",
        {
            "video": "abcdefghijk",
            "unexpected": True,
        },
    )

    assert response.ok is False
    assert response.error["code"] == "VALIDATION_ERROR"
    assert response.error["details"]["field"] == "unexpected"
    assert response.error["details"]["validator"] == "additionalProperties"
    handler.assert_not_called()


def test_valid_arguments_reach_handler(registry):
    handler = Mock(return_value={"video_id": "abcdefghijk"})
    registry._handle_get_video_details = handler

    arguments = {"video": "abcdefghijk"}

    response = registry.dispatch("get_video_details", arguments)

    assert response.ok is True
    assert response.data == {"video_id": "abcdefghijk"}
    handler.assert_called_once_with(arguments)


def test_all_legacy_tool_schemas_reject_unexpected_properties(registry):
    definitions = registry.get_tool_definitions()

    assert len(definitions) == 9

    for definition in definitions:
        assert (
            definition["inputSchema"]["additionalProperties"] is False
        ), f"Unexpected properties are allowed for {definition['name']}"
