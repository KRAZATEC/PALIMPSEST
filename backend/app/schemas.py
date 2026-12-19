from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


Short = Annotated[str, Field(min_length=1, max_length=120, pattern=r"\S")]
Content = Annotated[str, Field(min_length=1, max_length=4096, pattern=r"\S")]


class Source(Model):
    label: Short
    kind: Literal["EXTERNAL_DOCUMENT", "TOOL", "USER", "SYSTEM_REGISTRY"] = (
        "EXTERNAL_DOCUMENT"
    )
    family: Short | None = None


class Edit(Model):
    content: Content
    expected_revision: int


class Memory(Model):
    source_id: Short
    content: Content
    memory_type: Literal["FACT", "PREFERENCE", "OBSERVATION", "PROCEDURE", "EVENT"] = (
        "FACT"
    )
    expires: int | None = Field(None, ge=0)
