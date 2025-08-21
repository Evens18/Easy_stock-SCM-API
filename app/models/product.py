from sqlalchemy import Column, Integer, String, Numeric, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base

class Product(Base):
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(200), nullable=False, index=True)
    description = Column(String(500))
    prix_unitaire = Column(Numeric(10, 2), nullable=False)
    stock_disponible = Column(Integer, default=0, nullable=False)
    stock_minimum = Column(Integer, default=5, nullable=False)  # Seuil d'alerte
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relations
    order_lines = relationship("OrderLine", back_populates="product")
    
    @property
    def is_low_stock(self) -> bool:
        """Vérifie si le stock est bas"""
        return self.stock_disponible <= self.stock_minimum # type: ignore