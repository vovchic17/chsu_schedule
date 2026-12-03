from pydantic import BaseModel, TypeAdapter, model_validator


class Group(BaseModel):
    """Student group model."""

    id: int
    title: str

    @model_validator(mode="before")
    @classmethod
    def _from_pair(cls, data: object) -> object:
        if not isinstance(data, (list, tuple)):
            return data
        if len(data) != 2:  # noqa: PLR2004
            msg = f"Expected a [id, title] pair, got: {data!r}"
            raise ValueError(msg)
        return {"id": data[0], "title": data[1]}


GroupList = TypeAdapter(list[Group])
