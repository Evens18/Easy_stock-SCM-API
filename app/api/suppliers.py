from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from app.db.session import get_db
from app.models.supplier import Supplier
from app.models.order import Order, OrderStatus
from app.models.user import User
from app.schemas.supplier import SupplierCreate, SupplierUpdate, Supplier as SupplierSchema, SupplierWithStats
from app.api.auth import get_current_user
from app.utils.pagination import PaginationParams, PaginatedResponse, paginate_query

router = APIRouter()

@router.get("/", response_model=PaginatedResponse[SupplierSchema])
def get_suppliers(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    search: str = Query(None, description="Recherche par nom, contact ou ville"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupérer la liste des fournisseurs avec pagination et filtres"""
    pagination = PaginationParams(page=page, size=size)
    query = db.query(Supplier)
    
    # Filtre de recherche
    if search:
        query = query.filter(or_(
            Supplier.nom.contains(search),
            Supplier.contact.contains(search),
            Supplier.ville.contains(search)
        ))
    
    # Ordonner par nom
    query = query.order_by(Supplier.nom)
    
    items, total = paginate_query(query, pagination)
    
    return PaginatedResponse.create(items, total, pagination)

@router.get("/{supplier_id}", response_model=SupplierWithStats)
def get_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupérer un fournisseur par son ID avec ses statistiques"""
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fournisseur non trouvé"
        )
    
    # Calculer les statistiques
    total_orders = db.query(func.count(Order.id)).filter(Order.supplier_id == supplier_id).scalar() or 0
    pending_orders = db.query(func.count(Order.id)).filter(
        Order.supplier_id == supplier_id,
        Order.statut.in_([OrderStatus.EN_COURS, OrderStatus.EN_RETARD])
    ).scalar() or 0
    completed_orders = db.query(func.count(Order.id)).filter(
        Order.supplier_id == supplier_id,
        Order.statut == OrderStatus.LIVREE
    ).scalar() or 0
    
    supplier_dict = SupplierSchema.from_orm(supplier).dict()
    supplier_dict.update({
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "completed_orders": completed_orders
    })
    
    return SupplierWithStats(**supplier_dict)

@router.post("/", response_model=SupplierSchema, status_code=status.HTTP_201_CREATED)
def create_supplier(
    supplier_data: SupplierCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Créer un nouveau fournisseur"""
    # Vérifier si un fournisseur avec le même nom existe déjà
    existing_supplier = db.query(Supplier).filter(Supplier.nom == supplier_data.nom).first()
    if existing_supplier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Un fournisseur avec ce nom existe déjà"
        )
    
    # Vérifier l'email s'il est fourni
    if supplier_data.email:
        existing_email = db.query(Supplier).filter(Supplier.email == supplier_data.email).first()
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Un fournisseur avec cet email existe déjà"
            )
    
    db_supplier = Supplier(**supplier_data.dict())
    db.add(db_supplier)
    db.commit()
    db.refresh(db_supplier)
    
    return db_supplier

@router.put("/{supplier_id}", response_model=SupplierSchema)
def update_supplier(
    supplier_id: int,
    supplier_data: SupplierUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mettre à jour un fournisseur"""
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fournisseur non trouvé"
        )
    
    # Vérifier si le nom existe déjà (si modifié)
    if supplier_data.nom and supplier_data.nom != supplier.nom:
        existing_supplier = db.query(Supplier).filter(
            Supplier.nom == supplier_data.nom,
            Supplier.id != supplier_id
        ).first()
        if existing_supplier:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Un fournisseur avec ce nom existe déjà"
            )
    
    # Vérifier l'email s'il est modifié
    if supplier_data.email and supplier_data.email != supplier.email:
        existing_email = db.query(Supplier).filter(
            Supplier.email == supplier_data.email,
            Supplier.id != supplier_id
        ).first()
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Un fournisseur avec cet email existe déjà"
            )
    
    # Mettre à jour les champs
    update_data = supplier_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(supplier, field, value)
    
    db.commit()
    db.refresh(supplier)
    
    return supplier

@router.delete("/{supplier_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Supprimer un fournisseur"""
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fournisseur non trouvé"
        )
    
    # Vérifier s'il y a des commandes liées à ce fournisseur
    orders_count = db.query(func.count(Order.id)).filter(Order.supplier_id == supplier_id).scalar()
    if orders_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Impossible de supprimer ce fournisseur car il est lié à des commandes"
        )
    
    db.delete(supplier)
    db.commit()

@router.get("/{supplier_id}/orders")
def get_supplier_orders(
    supplier_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupérer les commandes d'un fournisseur"""
    # Vérifier que le fournisseur existe
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fournisseur non trouvé"
        )
    
    pagination = PaginationParams(page=page, size=size)
    query = db.query(Order).filter(Order.supplier_id == supplier_id).order_by(Order.date_commande.desc())
    
    items, total = paginate_query(query, pagination)
    
    return PaginatedResponse.create(items, total, pagination)