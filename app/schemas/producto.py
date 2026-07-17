from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class ProductoBase(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=100)
    codigo_barras: Optional[str] = Field(None, max_length=50)
    precio_unitario: float = Field(..., gt=0)
    stock: int = Field(0, ge=0)
    stock_minimo: int = Field(5, ge=0)

class ProductoCreate(ProductoBase):
    empresa_id: int
    categoria_id: int
    lote_id: int

class ProductoUpdate(BaseModel):
    nombre: Optional[str] = Field(None, min_length=2, max_length=100)
    codigo_barras: Optional[str] = Field(None, max_length=50)
    precio_unitario: Optional[float] = Field(None, gt=0)
    stock: Optional[int] = Field(None, ge=0)
    stock_minimo: Optional[int] = Field(None, ge=0)
    categoria_id: Optional[int] = None
    lote_id: Optional[int] = None

class ProductoResponse(ProductoBase):
    id: int
    empresa_id: int
    categoria_id: int
    lote_id: int
    fecha_registro: datetime
    activo: bool

    class Config:
        orm_mode = True
        from_attributes = True
