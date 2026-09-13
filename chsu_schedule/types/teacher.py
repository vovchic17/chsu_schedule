from pydantic import BaseModel, TypeAdapter, model_validator


class Teacher(BaseModel):
    """Teacher model."""

    id: int
    name: str

    @model_validator(mode="before")
    @classmethod
    def _from_pair(cls, data: list[str]) -> dict[str, str]:
        if not isinstance(data, (list, tuple)) or len(data) != 2:  # noqa: PLR2004
            msg = f"Expected a [id, name] pair, got: {data!r}"
            raise ValueError(msg)
        return {"id": data[0], "name": data[1]}


TeacherList = TypeAdapter(list[Teacher])
