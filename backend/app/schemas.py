from enum import Enum
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator


class EntityType(str, Enum):
    PERSON = 'PERSON'
    EMAIL = 'EMAIL'
    PHONE = 'PHONE'


class Schema(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Document(Schema):
    text: str = Field(strict=True, min_length=1, max_length=10000)

    @field_validator('text')
    @classmethod
    def meaningful(cls, text):
        if not text.strip():
            raise ValueError('Text must contain non-whitespace characters.')
        try:
            text.encode('utf-8')
        except UnicodeEncodeError:
            raise ValueError('Text contains invalid Unicode surrogate characters.') from None
        return text  # Never strip/normalize the text: offsets refer to the original.


class AnalyzeRequest(Document):
    mode: Literal['hybrid', 'regex'] = 'hybrid'


class SpanRef(Schema):
    id: str = Field(min_length=20, max_length=20)
    start: StrictInt = Field(ge=0)
    end: StrictInt = Field(gt=0)
    label: EntityType


class Entity(SpanRef):
    detectors: list[str]
    group_id: str
    placeholder: str
    confidence: None = None


class AnalyzeResponse(Schema):
    document_hash: str
    engine_version: str
    mode: Literal['hybrid', 'regex']
    offset_unit: Literal['unicode_code_point'] = 'unicode_code_point'
    spans: list[Entity]
    warnings: list[str]


class RenderRequest(Document):
    document_hash: str = Field(pattern=r'^[a-f0-9]{64}$')
    spans: list[SpanRef] = Field(max_length=500)
    selected_ids: list[str] = Field(max_length=500)


class RenderResponse(Schema):
    document_hash: str
    masked_text: str
    replaced_occurrences: int
    retained_occurrences: int
    unique_replacements: int
    warnings: list[str]
