from pydantic import BaseModel, EmailStr, validator
from typing import Optional
from datetime import datetime

class SupplierBase(BaseModel):
    nom: str
    contact: Optional[str] = None
    telephone: Optional[str] = None
    email: Optional[EmailStr] = None
    adresse: Optional[str] = None
    ville: Optional[str] = None
    pays: str = "Gabon"

class SupplierCreate(SupplierBase):
    @validator('nom')
    def nom_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Le nom du fournisseur est obligatoire')
        return v.strip()

class SupplierUpdate(BaseModel):
    nom: Optional[str] = None
    contact: Optional[str] = None
    telephone: Optional[str] = None
    email: Optional[EmailStr] = None
    adresse: Optional[str] = None
    ville: Optional[str] = None
    pays: Optional[str] = None

class SupplierInDB(SupplierBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class Supplier(SupplierInDB):
    pass

class SupplierWithStats(Supplier):
    total_orders: int = 0
    pending_orders: int = 0
    completed_orders: int = 0