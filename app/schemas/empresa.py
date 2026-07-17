from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional

class EmpresaBase(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=100)
    ruc: str = Field(..., min_length=11, max_length=11)
    direccion: Optional[str] = Field(None, max_length=200)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)

    @validator('ruc')
    def validate_ruc(cls, v):
        if not v.isdigit():
            raise ValueError('El RUC debe contener solo dígitos')
        if len(v) != 11:
            raise ValueError('El RUC debe tener exactamente 11 dígitos')
        return v

    @validator('email')
    def validate_email(cls, v):
        if v:
            if '@' not in v or '.' not in v:
                raise ValueError('El correo electrónico no es válido')
        return v

class EmpresaCreate(EmpresaBase):
    pass

class EmpresaUpdate(BaseModel):
    nombre: Optional[str] = Field(None, min_length=2, max_length=100)
    ruc: Optional[str] = Field(None, min_length=11, max_length=11)
    direccion: Optional[str] = Field(None, max_length=200)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)

    @validator('ruc')
    def validate_ruc(cls, v):
        if v is not None:
            if not v.isdigit():
                raise ValueError('El RUC debe contener solo dígitos')
            if len(v) != 11:
                raise ValueError('El RUC debe tener exactamente 11 dígitos')
        return v

    @validator('email')
    def validate_email(cls, v):
        if v:
            if '@' not in v or '.' not in v:
                raise ValueError('El correo electrónico no es válido')
        return v

class EmpresaResponse(EmpresaBase):
    id: int
    fecha_registro: datetime
    activo: bool

    class Config:
        orm_mode = True
        from_attributes = True
