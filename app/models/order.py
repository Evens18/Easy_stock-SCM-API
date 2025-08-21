from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Numeric, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base
import enum

class OrderStatus(str, enum.Enum):
    EN_COURS = "en_cours"
    LIVREE = "livree"
    ANNULEE = "annulee"
    EN_RETARD = "en_retard"

class Order(Base):
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    date_commande = Column(DateTime(timezone=True), server_default=func.now())
    date_livraison_estimee = Column(DateTime(timezone=True))
    date_livraison_reelle = Column(DateTime(timezone=True), nullable=True)
    statut = Column(Enum(OrderStatus), default=OrderStatus.EN_COURS, nullable=False)
    numero_commande = Column(String(50), unique=True, index=True)  # Format: CMD-YYYY-XXXX
    notes = Column(String(1000))
    
    # Clés étrangères
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relations
    user = relationship("User", back_populates="orders")
    supplier = relationship("Supplier", back_populates="orders")
    order_lines = relationship("OrderLine", back_populates="order", cascade="all, delete-orphan")
    
    @property
    def total_amount(self) -> float:
        """Calcule le montant total de la commande"""
        return sum(line.subtotal for line in self.order_lines)
    
    @property
    def total_items(self) -> int:
        """Calcule le nombre total d'articles"""
        return sum(line.quantite for line in self.order_lines)

class OrderLine(Base):
    __tablename__ = "order_lines"
    
    id = Column(Integer, primary_key=True, index=True)
    quantite = Column(Integer, nullable=False)
    prix_unitaire = Column(Numeric(10, 2), nullable=False)  # Prix au moment de la commande
    
    # Clés étrangères
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    
    # Relations
    order = relationship("Order", back_populates="order_lines")
    product = relationship("Product", back_populates="order_lines")
    
    @property
    def subtotal(self) -> float:
        """Calcule le sous-total de la ligne"""
        return float(self.quantite * self.prix_unitaire) # type: ignore