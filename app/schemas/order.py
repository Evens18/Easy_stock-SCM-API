from pydantic import BaseModel, validator
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from app.models.order import OrderStatus

class OrderLineBase(BaseModel):
    product_id: int
    quantite: int
    prix_unitaire: Decimal

class OrderLineCreate(OrderLineBase):
    @validator('quantite')
    def quantite_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError('La quantité doit être positive')
        return v

class OrderLineInDB(OrderLineBase):
    id: int
    order_id: int
    
    class Config:
        from_attributes = True

class OrderLineWithProduct(OrderLineInDB):
    product_nom: Optional[str] = None
    subtotal: float

class OrderBase(BaseModel):
    date_livraison_estimee: Optional[datetime] = None
    supplier_id: int
    notes: Optional[str] = None

class OrderCreate(OrderBase):
    order_lines: List[OrderLineCreate]
    
    @validator('order_lines')
    def order_lines_must_not_be_empty(cls, v):
        if not v:
            raise ValueError('La commande doit contenir au moins un article')
        return v

class OrderUpdate(BaseModel):
    date_livraison_estimee: Optional[datetime] = None
    date_livraison_reelle: Optional[datetime] = None
    statut: Optional[OrderStatus] = None
    notes: Optional[str] = None

class OrderInDB(OrderBase):
    id: int
    date_commande: datetime
    date_livraison_reelle: Optional[datetime] = None
    statut: OrderStatus
    numero_commande: str
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class Order(OrderInDB):
    order_lines: List[OrderLineWithProduct] = []
    user_nom: Optional[str] = None
    supplier_nom: Optional[str] = None
    total_amount: float = 0.0
    total_items: int = 0

class OrderSummary(BaseModel):
    id: int
    numero_commande: str
    date_commande: datetime
    statut: OrderStatus
    supplier_nom: str
    total_amount: float
    total_items: int

class DashboardStats(BaseModel):
    total_orders: int = 0
    pending_orders: int = 0
    completed_orders: int = 0
    cancelled_orders: int = 0
    overdue_orders: int = 0
    low_stock_products: int = 0
    total_products: int = 0
    total_suppliers: int = 0
    recent_orders: List[OrderSummary] = []