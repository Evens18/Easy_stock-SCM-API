from typing import Generic, TypeVar, List
from pydantic import BaseModel
from sqlalchemy.orm import Query

T = TypeVar('T')

class PaginationParams(BaseModel):
    page: int = 1
    size: int = 10
    
    def get_offset(self) -> int:
        return (self.page - 1) * self.size
    
    def get_limit(self) -> int:
        return self.size

class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    size: int
    pages: int
    
    @classmethod
    def create(cls, items: List[T], total: int, pagination: PaginationParams):
        pages = (total + pagination.size - 1) // pagination.size  # Calcul du nombre de pages
        return cls(
            items=items,
            total=total,
            page=pagination.page,
            size=pagination.size,
            pages=pages
        )

def paginate_query(query: Query, pagination: PaginationParams) -> tuple:
    """
    Applique la pagination à une requête SQLAlchemy
    Retourne (items, total)
    """
    total = query.count()
    items = query.offset(pagination.get_offset()).limit(pagination.get_limit()).all()
    return items, total