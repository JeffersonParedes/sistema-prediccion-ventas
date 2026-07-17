from pydantic import BaseModel, Field
from datetime import date, datetime
from typing import Optional

class LoteBase(BaseModel):
    codigo: str = Field(..., min_length=2, max_length=50)
    fecha_caducidad: Optional[date] = None
    proveedor: Optional[str] = Field(None, max_length=100)
    costo_total: Optional[float] = Field(None, ge=0)

class LoteCreate(LoteBase):
    empresa_id: int

class LoteUpdate(BaseModel):
    codigo: Optional[str] = Field(None, min_length=2, max_length=50)
    fecha_caducidad: Optional[date] = None
    proveedor: Optional[str] = Field(None, max_length=100)
    costo_total: Optional[float] = Field(None, ge=0)

class LoteResponse(LoteBase):
    id: int
    empresa_id: int
    fecha_ingreso: datetime
    activo: bool

    class Config:
        orm_mode = True
        from_attributes = True
