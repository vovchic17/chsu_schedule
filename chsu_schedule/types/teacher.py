from pydantic import BaseModel, TypeAdapter, model_validator


class Teacher(BaseModel):
    """Teacher model."""

    id: int
    name: str

    @model_validator(mode="before")
    @classmethod
    def _from_pair(cls, data: object) -> object:
        if not isinstance(data, (list, tuple)):
            return data
        if len(data) != 2:  # noqa: PLR2004
            msg = f"Expected a [id, name] pair, got: {data!r}"
            raise ValueError(msg)
        return {"id": data[0], "name": data[1]}


TeacherList = TypeAdapter(list[Teacher])
