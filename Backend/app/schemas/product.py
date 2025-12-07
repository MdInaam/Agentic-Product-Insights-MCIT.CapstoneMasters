from pydantic import BaseModel

class ProductBase(BaseModel):
    name: str
    description: str | None = ""
    category: str | None = ""

class ProductCreate(ProductBase):
    pass  # same fields for now; can change later if needed

class ProductRead(ProductBase):
    id: int

    class Config:
        from_attributes = True  # so Pydantic can read from SQLAlchemy models
