from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, products, suppliers, orders
from app.core.config import settings
from app.db.session import engine
from app.db.base import Base




app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.DESCRIPTION,
    version=settings.VERSION,
    docs_url=settings.DOCS_URL,
    redoc_url=settings.REDOC_URL
)

# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En production, spécifier les domaines autorisés
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inclusion des routes
app.include_router(auth.router, prefix="/api/v1/auth", tags=["authentication"])
app.include_router(products.router, prefix="/api/v1/products", tags=["products"])
app.include_router(suppliers.router, prefix="/api/v1/suppliers", tags=["suppliers"])
app.include_router(orders.router, prefix="/api/v1/orders", tags=["orders"])

@app.get("/")
async def root():
    return {
        "message": settings.API_MESSAGE,
        "version": settings.VERSION,
        "docs": settings.DOCS_URL
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

# Créer les tables au démarrage
@app.on_event("startup")
async def startup_event():
    # Base.metadata.create_all(bind=engine) <- desactiver pour ne pas crée à chaque fois des tables aux demarage
    pass
