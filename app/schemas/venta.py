from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class VentaBase(BaseModel):
    cantidad: int = Field(..., gt=0)

class VentaCreate(VentaBase):
    producto_id: int
    empresa_id: Optional[int] = None
    precio_unitario: Optional[float] = None
    total: Optional[float] = None

class VentaResponse(VentaBase):
    id: int
    empresa_id: int
    producto_id: int
    precio_unitario: float
    total: float
    fecha: datetime

    class Config:
        orm_mode = True
        from_attributes = True
