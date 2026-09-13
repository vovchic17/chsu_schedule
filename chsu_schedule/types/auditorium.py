from pydantic import BaseModel, TypeAdapter, model_validator


class Auditorium(BaseModel):
    """Auditorium model."""

    id: int
    title: str

    @model_validator(mode="before")
    @classmethod
    def _from_pair(cls, data: list[str]) -> dict[str, str]:
        if not isinstance(data, (list, tuple)) or len(data) != 2:  # noqa: PLR2004
            msg = f"Expected a [id, title] pair, got: {data!r}"
            raise ValueError(msg)
        return {"id": data[0], "title": data[1]}


class Building(BaseModel):
    """Building model."""

    id: int
    name: str
    auditoriums: list[Auditorium]

    @model_validator(mode="before")
    @classmethod
    def _from_triplet(cls, data: list) -> dict[str, str]:
        if not isinstance(data, (list, tuple)) or len(data) != 3:  # noqa: PLR2004
            msg = f"Expected a [id, name, auditoriums] triplet, got: {data!r}"
            raise ValueError(msg)
        return {"id": data[0], "name": data[1], "auditoriums": data[2]}


BuildingList = TypeAdapter(list[Building])
