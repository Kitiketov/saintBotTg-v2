"""Check the published client contract against the FastAPI operation schemas."""

import json
import os
from pathlib import Path
from typing import Any

import yaml
from app.main import create_app

ROOT = Path(__file__).resolve().parents[1]
METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}
ANNOTATIONS = {"title", "description", "examples", "example"}


def schema(value: Any, document: dict[str, Any]) -> Any:
    if isinstance(value, list):
        return [schema(item, document) for item in value]
    if not isinstance(value, dict):
        return value
    if "$ref" in value:
        target = document
        for key in value["$ref"].removeprefix("#/").split("/"):
            target = target[key]
        return schema(target, document)
    result = {
        key: schema(item, document)
        for key, item in value.items()
        if key not in ANNOTATIONS
    }
    if "properties" in value:
        result["properties"] = {
            key: schema(item, document) for key, item in value["properties"].items()
        }
    if "required" in result:
        if result["required"]:
            result["required"] = sorted(result["required"])
        else:
            del result["required"]
    if "const" in result:
        result["enum"] = [result.pop("const")]
    if result.get("format") == "uri" and result.get("minLength") == 1:
        del result["minLength"]
    return result


def media_schemas(content: dict[str, Any], document: dict[str, Any]) -> dict[str, Any]:
    return {
        name: schema(media.get("schema", {}), document)
        for name, media in content.items()
    }


def operations(document: dict[str, Any]) -> dict[tuple[str, str], Any]:
    return {
        (method, path): operation
        for path, methods in document["paths"].items()
        for method, operation in methods.items()
        if method in METHODS
    }


def parameters(
    operation: dict[str, Any], document: dict[str, Any]
) -> dict[tuple[str, str], Any]:
    result = {}
    for parameter in operation.get("parameters", []):
        location = parameter["in"]
        shape = schema(parameter["schema"], document)
        if location == "query" and not parameter.get("required"):
            choices = shape.get("anyOf", [])
            non_null = [choice for choice in choices if choice != {"type": "null"}]
            if len(choices) == 2 and len(non_null) == 1:
                shape = non_null[0]
        result[location, parameter["name"]] = (parameter.get("required", False), shape)
    return result


def drift(contract: dict[str, Any], runtime: dict[str, Any]) -> list[str]:
    expected, actual = operations(contract), operations(runtime)
    errors = [
        *(
            f"Missing operation: {method} {path}"
            for method, path in sorted(expected.keys() - actual.keys())
        ),
        *(
            f"Unpublished operation: {method} {path}"
            for method, path in sorted(actual.keys() - expected.keys())
        ),
    ]
    for name in sorted(expected.keys() & actual.keys()):
        left, right = expected[name], actual[name]
        label = " ".join(name)
        if left["operationId"] != right["operationId"]:
            errors.append(f"{label}: operationId differs")
        if left.get("security", contract.get("security", [])) != right.get(
            "security", runtime.get("security", [])
        ):
            errors.append(f"{label}: security differs")
        if parameters(left, contract) != parameters(right, runtime):
            errors.append(f"{label}: parameters differ")
        left_body, right_body = (
            left.get("requestBody", {}),
            right.get("requestBody", {}),
        )
        right_shape = media_schemas(right_body.get("content", {}), runtime)
        display_name = (
            right_shape.get("application/json", {})
            .get("properties", {})
            .get("display_name", {})
        )
        # Publishing this server fallback makes the optional field required in TS.
        if (
            right["operationId"] == "exchange_bot_session"
            and display_name.get("default") == ""
        ):
            del display_name["default"]
        if (
            left_body.get("required", False),
            media_schemas(left_body.get("content", {}), contract),
        ) != (
            right_body.get("required", False),
            right_shape,
        ):
            errors.append(f"{label}: request body differs")
        left_responses, right_responses = left["responses"], right["responses"]
        left_success = {status for status in left_responses if status.startswith("2")}
        right_success = {status for status in right_responses if status.startswith("2")}
        if (
            left_success != right_success
            or right_responses.keys() - left_responses.keys()
        ):
            errors.append(f"{label}: response codes differ")
        # FastAPI documents its default 422 type. The application installs its own handler.
        for status in sorted(
            (left_responses.keys() & right_responses.keys()) - {"422"}
        ):
            if media_schemas(
                left_responses[status].get("content", {}), contract
            ) != media_schemas(right_responses[status].get("content", {}), runtime):
                errors.append(f"{label}: {status} response body differs")
    published = contract["components"].get("securitySchemes", {})
    implemented = runtime["components"].get("securitySchemes", {})
    if schema(published, contract) != schema(implemented, runtime):
        errors.append("Security schemes differ")
    return errors


def main() -> None:
    os.environ.setdefault(
        "SANTA_DATABASE_URL", "postgresql+asyncpg://schema:unused@localhost/schema"
    )
    with (ROOT / "contracts" / "openapi.yaml").open(encoding="utf-8") as source:
        contract = yaml.safe_load(source)
    runtime = json.loads(json.dumps(create_app().openapi()))
    errors = drift(contract, runtime)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"OpenAPI matches {len(operations(runtime))} runtime operations")


if __name__ == "__main__":
    main()
