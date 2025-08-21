from typing import List, Dict
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.product import Product
from app.models.order import Order, OrderStatus
import logging

logger = logging.getLogger(__name__)

class NotificationService:
    def __init__(self, db: Session):
        self.db = db

    def check_low_stock_alerts(self) -> List[Dict]:
        """Vérifie les produits en rupture de stock"""
        low_stock_products = self.db.query(Product).filter(
            Product.stock_disponible <= Product.stock_minimum
        ).all()
        
        alerts = []
        for product in low_stock_products:
            alerts.append({
                "type": "low_stock",
                "message": f"Stock faible pour {product.nom}",
                "details": {
                    "product_id": product.id,
                    "product_name": product.nom,
                    "current_stock": product.stock_disponible,
                    "minimum_stock": product.stock_minimum
                },
                "severity": "warning" if product.stock_disponible > 0 else "critical",
                "created_at": datetime.now(timezone.utc)
            })
        
        return alerts

    def check_overdue_orders(self) -> List[Dict]:
        """Vérifie les commandes en retard"""
        today = datetime.now(timezone.utc)
        overdue_orders = self.db.query(Order).filter(
            Order.statut == OrderStatus.EN_COURS,
            Order.date_livraison_estimee < today
        ).all()
        
        alerts = []
        for order in overdue_orders:
            days_overdue = (today - order.date_livraison_estimee).days
            alerts.append({
                "type": "overdue_order",
                "message": f"Commande {order.numero_commande} en retard de {days_overdue} jour(s)",
                "details": {
                    "order_id": order.id,
                    "order_number": order.numero_commande,
                    "days_overdue": days_overdue,
                    "supplier_name": order.supplier.nom,
                    "estimated_delivery": order.date_livraison_estimee.isoformat()
                },
                "severity": "high" if days_overdue > 7 else "medium",
                "created_at": datetime.now(timezone.utc)
            })
        
        return alerts

    def get_all_notifications(self) -> List[Dict]:
        """Récupère toutes les notifications"""
        notifications = []
        
        # Alertes stock bas
        notifications.extend(self.check_low_stock_alerts())
        
        # Alertes commandes en retard
        notifications.extend(self.check_overdue_orders())
        
        # Trier par sévérité et date
        severity_order = {"critical": 0, "high": 1, "warning": 2, "medium": 3, "low": 4}
        notifications.sort(
            key=lambda x: (severity_order.get(x["severity"], 5), x["created_at"]),
            reverse=True
        )
        
        return notifications

    def mark_orders_as_overdue(self) -> int:
        """Marque les commandes en retard et retourne le nombre de commandes mises à jour"""
        today = datetime.now(timezone.utc)
        updated = self.db.query(Order).filter(
            Order.statut == OrderStatus.EN_COURS,
            Order.date_livraison_estimee < today
        ).update({"statut": OrderStatus.EN_RETARD})
        
        self.db.commit()
        return updated