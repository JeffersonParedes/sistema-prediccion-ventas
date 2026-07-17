from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class CategoriaBase(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=50)
    descripcion: Optional[str] = None

class CategoriaCreate(CategoriaBase):
    empresa_id: int

class CategoriaUpdate(BaseModel):
    nombre: Optional[str] = Field(None, min_length=2, max_length=50)
    descripcion: Optional[str] = None

class CategoriaResponse(CategoriaBase):
    id: int
    empresa_id: int
    fecha_registro: datetime

    class Config:
        orm_mode = True
        from_attributes = True
