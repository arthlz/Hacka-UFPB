from pydantic import BaseModel as PydanticModel
from pydantic import ConfigDict


class BaseModel(PydanticModel):
    model_config = ConfigDict(extra="forbid")
