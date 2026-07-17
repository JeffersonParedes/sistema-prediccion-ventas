from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class Empresa(Base):
    __tablename__ = "empresas"
    
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    ruc = Column(String(20), unique=True, nullable=False)
    direccion = Column(String(200))
    telefono = Column(String(20))
    email = Column(String(100))
    fecha_registro = Column(DateTime, server_default=func.now())
    activo = Column(Boolean, default=True)
    
    categorias = relationship("Categoria", back_populates="empresa", cascade="all, delete-orphan")
    lotes = relationship("Lote", back_populates="empresa", cascade="all, delete-orphan")
    productos = relationship("Producto", back_populates="empresa", cascade="all, delete-orphan")
    ventas = relationship("Venta", back_populates="empresa", cascade="all, delete-orphan")