"""
Stage 4 — the schema: the shape every stored record must satisfy.
A record that fails any of these checks goes to errors.json instead of books.json.
"""

from pydantic import BaseModel, Field, field_validator


class BookRecord(BaseModel):
    title: str
    product_url: str                # canonical identity of the record
    price_gbp: float                # clean numeric price
    price_text: str                 # original text, kept side by side
    availability_text: str
    in_stock: bool
    stock_count: int | None = None
    rating: int = Field(ge=1, le=5)
    rating_text: str
    description: str | None = None  # null is fine — some books have none
    source_page: str
    fetched_at: str

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("title must not be empty")
        return v.strip()

    @field_validator("product_url", "source_page")
    @classmethod
    def must_be_absolute_https(cls, v: str) -> str:
        if not v or not v.startswith("https://"):
            raise ValueError("URL must be absolute and start with https://")
        return v

    @field_validator("price_gbp")
    @classmethod
    def price_must_be_positive(cls, v: float) -> float:
        if v < 0:
            raise ValueError("price_gbp must not be negative")
        return v
