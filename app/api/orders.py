from typing import List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, and_, or_
from app.db.session import get_db
from app.models.order import Order, OrderLine, OrderStatus
from app.models.product import Product
from app.models.supplier import Supplier
from app.models.user import User
from app.schemas.order import (
    OrderCreate, OrderUpdate, Order as OrderSchema, 
    DashboardStats, OrderSummary, OrderLineWithProduct
)
from app.api.auth import get_current_user
from app.utils.pagination import PaginationParams, PaginatedResponse, paginate_query
from app.services.notification import NotificationService

router = APIRouter()

def generate_order_number(db: Session) -> str:
    """Génère un numéro de commande unique"""
    current_year = datetime.now().year
    count = db.query(func.count(Order.id)).filter(
        func.year(Order.date_commande) == current_year
    ).scalar()
    return f"CMD-{current_year}-{count + 1:04d}"

@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupérer les statistiques du tableau de bord"""
    # Statistiques des commandes
    total_orders = db.query(func.count(Order.id)).scalar() or 0
    pending_orders = db.query(func.count(Order.id)).filter(
        Order.statut.in_([OrderStatus.EN_COURS, OrderStatus.EN_RETARD])
    ).scalar() or 0
    
    completed_orders = db.query(func.count(Order.id)).filter(
        Order.statut == OrderStatus.LIVREE
    ).scalar() or 0
    
    cancelled_orders = db.query(func.count(Order.id)).filter(
        Order.statut == OrderStatus.ANNULEE
    ).scalar() or 0
    
    overdue_orders = db.query(func.count(Order.id)).filter(
        Order.statut == OrderStatus.EN_RETARD
    ).scalar() or 0
    
    # Statistiques des produits
    total_products = db.query(func.count(Product.id)).scalar() or 0
    low_stock_products = db.query(func.count(Product.id)).filter(
        Product.stock_disponible <= Product.stock_minimum
    ).scalar() or 0
    
    # Statistiques des fournisseurs
    total_suppliers = db.query(func.count(Supplier.id)).scalar() or 0
    
    # Commandes récentes
    recent_orders_query = db.query(Order).options(
        joinedload(Order.supplier)
    ).order_by(Order.date_commande.desc()).limit(5)
    
    recent_orders = []
    for order in recent_orders_query:
        recent_orders.append(OrderSummary(
            id=order.id, # type: ignore
            numero_commande=order.numero_commande, # type: ignore
            date_commande=order.date_commande, # type: ignore
            statut=order.statut, # type: ignore
            supplier_nom=order.supplier.nom,
            total_amount=order.total_amount,
            total_items=order.total_items
        ))
    
    return DashboardStats(
        total_orders=total_orders,
        pending_orders=pending_orders,
        completed_orders=completed_orders,
        cancelled_orders=cancelled_orders,
        overdue_orders=overdue_orders,
        low_stock_products=low_stock_products,
        total_products=total_products,
        total_suppliers=total_suppliers,
        recent_orders=recent_orders
    )

@router.get("/", response_model=PaginatedResponse[OrderSummary])
def get_orders(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    statut: OrderStatus = Query(None, description="Filtrer par statut"),
    supplier_id: int = Query(None, description="Filtrer par fournisseur"),
    search: str = Query(None, description="Recherche par numéro de commande"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupérer la liste des commandes avec pagination et filtres"""
    pagination = PaginationParams(page=page, size=size)
    query = db.query(Order).options(joinedload(Order.supplier))
    
    # Filtres
    if statut:
        query = query.filter(Order.statut == statut)
    
    if supplier_id:
        query = query.filter(Order.supplier_id == supplier_id)
    
    if search:
        query = query.filter(Order.numero_commande.contains(search))
    
    # Ordonner par date de commande décroissante
    query = query.order_by(Order.date_commande.desc())
    
    items, total = paginate_query(query, pagination)
    
    # Convertir en OrderSummary
    order_summaries = []
    for order in items:
        order_summaries.append(OrderSummary(
            id=order.id,
            numero_commande=order.numero_commande,
            date_commande=order.date_commande,
            statut=order.statut,
            supplier_nom=order.supplier.nom,
            total_amount=order.total_amount,
            total_items=order.total_items
        ))
    
    return PaginatedResponse.create(order_summaries, total, pagination)

@router.get("/{order_id}", response_model=OrderSchema)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupérer une commande par son ID"""
    order = db.query(Order).options(
        joinedload(Order.supplier),
        joinedload(Order.user),
        joinedload(Order.order_lines).joinedload(OrderLine.product)
    ).filter(Order.id == order_id).first()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Commande non trouvée"
        )
    
    # Construire la réponse avec toutes les informations
    order_lines = []
    for line in order.order_lines:
        order_lines.append(OrderLineWithProduct(
            id=line.id,
            order_id=line.order_id,
            product_id=line.product_id,
            quantite=line.quantite,
            prix_unitaire=line.prix_unitaire,
            product_nom=line.product.nom,
            subtotal=line.subtotal
        ))
    
    return OrderSchema(
        id=order.id, # type: ignore
        date_commande=order.date_commande, # type: ignore
        date_livraison_estimee=order.date_livraison_estimee, # type: ignore
        date_livraison_reelle=order.date_livraison_reelle, # type: ignore
        statut=order.statut, # type: ignore
        numero_commande=order.numero_commande, # type: ignore
        notes=order.notes, # type: ignore
        supplier_id=order.supplier_id, # type: ignore
        user_id=order.user_id, # type: ignore
        created_at=order.created_at, # type: ignore
        updated_at=order.updated_at, # type: ignore
        order_lines=order_lines,
        user_nom=order.user.nom,
        supplier_nom=order.supplier.nom,
        total_amount=order.total_amount,
        total_items=order.total_items
    )

@router.post("/", response_model=OrderSchema, status_code=status.HTTP_201_CREATED)
def create_order(
    order_data: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Créer une nouvelle commande"""
    # Vérifier que le fournisseur existe
    supplier = db.query(Supplier).filter(Supplier.id == order_data.supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fournisseur non trouvé"
        )
    
    # Vérifier que tous les produits existent et ont assez de stock
    for line_data in order_data.order_lines:
        product = db.query(Product).filter(Product.id == line_data.product_id).first()
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Produit avec ID {line_data.product_id} non trouvé"
            )
        
        if product.stock_disponible < line_data.quantite: # type: ignore
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Stock insuffisant pour {product.nom}. Stock disponible: {product.stock_disponible}"
            )
    
    # Créer la commande
    numero_commande = generate_order_number(db)
    db_order = Order(
        numero_commande=numero_commande,
        date_livraison_estimee=order_data.date_livraison_estimee,
        supplier_id=order_data.supplier_id,
        user_id=current_user.id,
        notes=order_data.notes,
        statut=OrderStatus.EN_COURS
    )
    
    db.add(db_order)
    db.flush()  # Pour obtenir l'ID de la commande
    
    # Créer les lignes de commande et mettre à jour le stock
    for line_data in order_data.order_lines:
        product = db.query(Product).filter(Product.id == line_data.product_id).first()
        
        db_order_line = OrderLine(
            order_id=db_order.id,
            product_id=line_data.product_id,
            quantite=line_data.quantite,
            prix_unitaire=line_data.prix_unitaire
        )
        db.add(db_order_line)
        
        # Décrémenter le stock
        product.stock_disponible -= line_data.quantite # type: ignore
    
    db.commit()
    
    # Recharger la commande avec toutes les relations
    return get_order(db_order.id, db, current_user) # type: ignore

@router.put("/{order_id}", response_model=OrderSchema)
def update_order(
    order_id: int,
    order_data: OrderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mettre à jour une commande"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Commande non trouvée"
        )
    
    # Vérifier si la commande peut être modifiée
    if order.statut == OrderStatus.LIVREE: # type: ignore
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Impossible de modifier une commande déjà livrée"
        )
    
    # Mettre à jour les champs
    update_data = order_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(order, field, value)
    
    # Si le statut devient "livrée", mettre la date de livraison
    if order_data.statut == OrderStatus.LIVREE and not order.date_livraison_reelle: # type: ignore
        order.date_livraison_reelle = datetime.utcnow() # type: ignore
    
    db.commit()
    
    return get_order(order_id, db, current_user)

@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Annuler une commande (remet le stock à jour)"""
    order = db.query(Order).options(joinedload(Order.order_lines)).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Commande non trouvée"
        )
    
    if order.statut == OrderStatus.LIVREE: # type: ignore
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Impossible d'annuler une commande déjà livrée"
        )
    
    if order.statut == OrderStatus.ANNULEE: # type: ignore
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cette commande est déjà annulée"
        )
    
    # Remettre le stock
    for line in order.order_lines:
        product = db.query(Product).filter(Product.id == line.product_id).first()
        if product:
            product.stock_disponible += line.quantite
    
    # Marquer comme annulée
    order.statut = OrderStatus.ANNULEE # type: ignore
    
    db.commit()

@router.get("/notifications/all")
def get_notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupérer toutes les notifications"""
    notification_service = NotificationService(db)
    return notification_service.get_all_notifications()

@router.post("/notifications/mark-overdue")
def mark_overdue_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Marquer les commandes en retard"""
    notification_service = NotificationService(db)
    updated_count = notification_service.mark_orders_as_overdue()
    return {"message": f"{updated_count} commandes marquées comme en retard"}