from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.db.session import get_db
from app.models.product import Product
from app.models.user import User
from app.schemas.product import ProductCreate, ProductUpdate, Product as ProductSchema, ProductStockUpdate
from app.api.auth import get_current_user
from app.utils.pagination import PaginationParams, PaginatedResponse, paginate_query

router = APIRouter()

@router.get("/", response_model=PaginatedResponse[ProductSchema])
def get_products(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    search: str = Query(None, description="Recherche par nom ou description"),
    low_stock_only: bool = Query(False, description="Afficher seulement les produits en stock faible"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupérer la liste des produits avec pagination et filtres"""
    pagination = PaginationParams(page=page, size=size)
    query = db.query(Product)
    
    # Filtre de recherche
    if search:
        query = query.filter(or_(
            Product.nom.contains(search),
            Product.description.contains(search)
        ))
    
    # Filtre stock faible
    if low_stock_only:
        query = query.filter(Product.stock_disponible <= Product.stock_minimum)
    
    # Ordonner par nom
    query = query.order_by(Product.nom)
    
    items, total = paginate_query(query, pagination)
    
    # Ajouter la propriété is_low_stock
    products_with_status = []
    for product in items:
        product_dict = ProductSchema.from_orm(product)
        products_with_status.append(product_dict)
    
    return PaginatedResponse.create(products_with_status, total, pagination)

@router.get("/{product_id}", response_model=ProductSchema)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupérer un produit par son ID"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produit non trouvé"
        )
    return product

@router.post("/", response_model=ProductSchema, status_code=status.HTTP_201_CREATED)
def create_product(
    product_data: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Créer un nouveau produit"""
    # Vérifier si un produit avec le même nom existe déjà
    existing_product = db.query(Product).filter(Product.nom == product_data.nom).first()
    if existing_product:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Un produit avec ce nom existe déjà"
        )
    
    db_product = Product(**product_data.dict())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    
    return db_product

@router.put("/{product_id}", response_model=ProductSchema)
def update_product(
    product_id: int,
    product_data: ProductUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mettre à jour un produit"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produit non trouvé"
        )
    
    # Vérifier si le nom existe déjà (si modifié)
    if product_data.nom and product_data.nom != product.nom:
        existing_product = db.query(Product).filter(
            Product.nom == product_data.nom,
            Product.id != product_id
        ).first()
        if existing_product:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Un produit avec ce nom existe déjà"
            )
    
    # Mettre à jour les champs
    update_data = product_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(product, field, value)
    
    db.commit()
    db.refresh(product)
    
    return product

@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Supprimer un produit"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produit non trouvé"
        )
    
    # Vérifier s'il y a des commandes liées à ce produit
    if product.order_lines:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Impossible de supprimer ce produit car il est lié à des commandes"
        )
    
    db.delete(product)
    db.commit()

@router.patch("/{product_id}/stock", response_model=ProductSchema)
def update_product_stock(
    product_id: int,
    stock_update: ProductStockUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mettre à jour le stock d'un produit"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produit non trouvé"
        )
    
    if stock_update.operation == "add":
        product.stock_disponible += stock_update.quantite # type: ignore
    elif stock_update.operation == "subtract":
        new_stock = product.stock_disponible - stock_update.quantite
        if new_stock < 0: # type: ignore
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Stock insuffisant pour cette opération"
            )
        product.stock_disponible = new_stock # type: ignore
    
    db.commit()
    db.refresh(product)
    
    return product

@router.get("/low-stock/alerts", response_model=List[ProductSchema])
def get_low_stock_products(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupérer tous les produits avec un stock faible"""
    products = db.query(Product).filter(
        Product.stock_disponible <= Product.stock_minimum
    ).order_by(Product.stock_disponible.asc()).all()
    
    return products