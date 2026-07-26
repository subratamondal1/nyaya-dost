import orjson
from pydantic import BaseModel


def parse_json_response[T: BaseModel](raw: str, schema: type[T]) -> T:
    cleaned: str = (
        raw.strip()
        .removeprefix("```json")
        .removeprefix("```")
        .removesuffix("```")
        .strip()
    )
    payload: object = orjson.loads(cleaned)
    return schema.model_validate(payload)
