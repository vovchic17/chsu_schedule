from typing import Self

from pydantic import BaseModel, TypeAdapter, model_validator


class Auditorium(BaseModel):
    """Auditorium model."""

    id: int
    title: str
    building_id: int | None = None

    @model_validator(mode="before")
    @classmethod
    def _from_pair(cls, data: object) -> object:
        if not isinstance(data, (list, tuple)):
            return data
        if len(data) != 2:  # noqa: PLR2004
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
    def _from_triplet(cls, data: object) -> object:
        if not isinstance(data, (list, tuple)):
            return data
        if len(data) != 3:  # noqa: PLR2004
            msg = f"Expected a [id, name, auditoriums] triplet, got: {data!r}"
            raise ValueError(msg)
        return {"id": data[0], "name": data[1], "auditoriums": data[2]}

    @model_validator(mode="after")
    def _link_auditoriums(self) -> Self:
        self.auditoriums = [
            auditorium.model_copy(update={"building_id": self.id})
            if auditorium.building_id != self.id
            else auditorium
            for auditorium in self.auditoriums
        ]
        return self


BuildingList = TypeAdapter(list[Building])
