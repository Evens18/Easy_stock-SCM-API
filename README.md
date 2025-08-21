# PME Supply Chain Management - Backend

Système de gestion de chaîne d'approvisionnement pour PME gabonaises - API Backend développée avec FastAPI.

## 🚀 Fonctionnalités

- **Authentification JWT** : Connexion sécurisée avec tokens
- **Gestion des produits** : CRUD complet avec suivi des stocks
- **Gestion des fournisseurs** : Base de données complète des partenaires
- **Gestion des commandes** : Création, suivi et mise à jour des commandes
- **Tableau de bord** : Statistiques en temps réel
- **Notifications** : Alertes pour stocks faibles et commandes en retard
- **API REST documentée** : Documentation Swagger automatique

## 🛠️ Technologies utilisées

- **FastAPI** : Framework web moderne et rapide
- **SQLAlchemy** : ORM Python puissant
- **Alembic** : Gestion des migrations de base de données
- **MySQL** : Base de données relationnelle
- **JWT** : Authentification par tokens

### 4. Ou installation manuelle
```bash
# Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows

# Installer les dépendances
pip install -r requirements.txt

# Configurer la base de données
alembic upgrade head

# Démarrer le serveur
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 📖 Utilisation

### Accès à l'API
- **API** : http://localhost:8000
- **Documentation** : http://localhost:8000/docs
- **ReDoc** : http://localhost:8000/redoc

### Endpoints principaux

#### Authentification
- `POST /api/v1/auth/register` - Inscription
- `POST /api/v1/auth/login` - Connexion
- `GET /api/v1/auth/me` - Profil utilisateur
- `PUT /api/v1/auth/change-password` - Changer mot de passe

#### Produits
- `GET /api/v1/products/` - Liste des produits (avec pagination)
- `POST /api/v1/products/` - Créer un produit
- `GET /api/v1/products/{id}` - Détails d'un produit
- `PUT /api/v1/products/{id}` - Modifier un produit
- `DELETE /api/v1/products/{id}` - Supprimer un produit
- `PATCH /api/v1/products/{id}/stock` - Mettre à jour le stock

#### Fournisseurs
- `GET /api/v1/suppliers/` - Liste des fournisseurs
- `POST /api/v1/suppliers/` - Créer un fournisseur
- `GET /api/v1/suppliers/{id}` - Détails d'un fournisseur
- `PUT /api/v1/suppliers/{id}` - Modifier un fournisseur
- `DELETE /api/v1/suppliers/{id}` - Supprimer un fournisseur

#### Commandes
- `GET /api/v1/orders/dashboard` - Statistiques du tableau de bord
- `GET /api/v1/orders/` - Liste des commandes
- `POST /api/v1/orders/` - Créer une commande
- `GET /api/v1/orders/{id}` - Détails d'une commande
- `PUT /api/v1/orders/{id}` - Modifier une commande
- `DELETE /api/v1/orders/{id}` - Annuler une commande

#### Notifications
- `GET /api/v1/orders/notifications/all` - Toutes les notifications
- `POST /api/v1/orders/notifications/mark-overdue` - Marquer les commandes en retard

## 🗄️ Structure de la base de données

### Tables principales
- **users** : Utilisateurs du système
- **products** : Catalogue des produits
- **suppliers** : Fournisseurs
- **orders** : Commandes
- **order_lines** : Lignes de commande (détails)

### Migrations de base de données
```bash
# Créer une nouvelle migration
alembic revision --autogenerate -m "Description"

# Appliquer les migrations
alembic upgrade head

# Revenir en arrière
alembic downgrade -1
```

### Santé de l'API
- Endpoint de santé : `GET /health`

## By Rick
