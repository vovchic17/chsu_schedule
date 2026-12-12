from typing import Self

from pydantic import BaseModel, TypeAdapter, model_validator

from ._records import unpack_record


class Auditorium(BaseModel):
    """
    An auditorium listed in the university directory.

    Attributes:
        id: ID used in schedule requests.
        title: Display name or room number.
        building_id: Parent building ID when available.

    """

    id: int
    title: str
    building_id: int | None = None

    @model_validator(mode="before")
    @classmethod
    def _from_pair(cls, data: object) -> object:
        """Convert the API's auditorium pair into named fields."""
        return unpack_record(data, ("id", "title"))


class Building(BaseModel):
    """
    A university building together with its auditoriums.

    Attributes:
        id: ID used to filter auditorium lookups by building.
        name: Display name as provided by CHSU.
        auditoriums: Rooms belonging to this building.

    """

    id: int
    name: str
    auditoriums: list[Auditorium]

    @model_validator(mode="before")
    @classmethod
    def _from_triplet(cls, data: object) -> object:
        """Convert the API's building triplet into named fields."""
        return unpack_record(data, ("id", "name", "auditoriums"))

    @model_validator(mode="after")
    def _link_auditoriums(self) -> Self:
        """Set the parent building ID on each nested auditorium."""
        self.auditoriums = [
            auditorium.model_copy(update={"building_id": self.id})
            if auditorium.building_id != self.id
            else auditorium
            for auditorium in self.auditoriums
        ]
        return self


BuildingList = TypeAdapter(list[Building])
