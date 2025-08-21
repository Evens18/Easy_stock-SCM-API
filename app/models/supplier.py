from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base

class Supplier(Base):
    __tablename__ = "suppliers"
    
    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(200), nullable=False, index=True)
    contact = Column(String(100))  # Nom du contact
    telephone = Column(String(20))
    email = Column(String(255))
    adresse = Column(String(500))
    ville = Column(String(100))
    pays = Column(String(100), default="Gabon")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relations
    orders = relationship("Order", back_populates="supplier")