from pydantic import BaseModel, validator
from typing import Optional
from datetime import datetime
from decimal import Decimal

class ProductBase(BaseModel):
    nom: str
    description: Optional[str] = None
    prix_unitaire: Decimal
    stock_disponible: int = 0
    stock_minimum: int = 5

class ProductCreate(ProductBase):
    @validator('prix_unitaire')
    def prix_unitaire_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError('Le prix unitaire doit être positif')
        return v
    
    @validator('stock_disponible', 'stock_minimum')
    def stock_must_be_non_negative(cls, v):
        if v < 0:
            raise ValueError('Le stock ne peut pas être négatif')
        return v

class ProductUpdate(BaseModel):
    nom: Optional[str] = None
    description: Optional[str] = None
    prix_unitaire: Optional[Decimal] = None
    stock_disponible: Optional[int] = None
    stock_minimum: Optional[int] = None
    
    @validator('prix_unitaire')
    def prix_unitaire_must_be_positive(cls, v):
        if v is not None and v <= 0:
            raise ValueError('Le prix unitaire doit être positif')
        return v

class ProductInDB(ProductBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class Product(ProductInDB):
    is_low_stock: bool

class ProductStockUpdate(BaseModel):
    quantite: int
    operation: str  # "add" ou "subtract"
    
    @validator('operation')
    def operation_must_be_valid(cls, v):
        if v not in ["add", "subtract"]:
            raise ValueError('Opération doit être "add" ou "subtract"')
        return v