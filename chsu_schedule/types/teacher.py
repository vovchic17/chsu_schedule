from pydantic import BaseModel, TypeAdapter, model_validator

from ._records import unpack_record


class Teacher(BaseModel):
    """
    A teacher from the university directory.

    Attributes:
        id: ID used in schedule requests.
        name: Full name as displayed by the university.

    """

    id: int
    name: str

    @model_validator(mode="before")
    @classmethod
    def _from_pair(cls, data: object) -> object:
        """Convert the API's ID and name pair into named fields."""
        return unpack_record(data, ("id", "name"))


TeacherList = TypeAdapter(list[Teacher])
