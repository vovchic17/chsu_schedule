from pydantic import BaseModel, TypeAdapter, model_validator

from ._records import unpack_record


class Group(BaseModel):
    """
    A student group from the university directory.

    Attributes:
        id: ID used in schedule requests.
        title: Group title as displayed by the university.

    """

    id: int
    title: str

    @model_validator(mode="before")
    @classmethod
    def _from_pair(cls, data: object) -> object:
        """Convert the API's ID and title pair into named fields."""
        return unpack_record(data, ("id", "title"))


GroupList = TypeAdapter(list[Group])
