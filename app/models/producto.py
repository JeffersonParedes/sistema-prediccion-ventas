from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class Producto(Base):
    __tablename__ = "productos"
    
    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id", ondelete="CASCADE"))
    categoria_id = Column(Integer, ForeignKey("categorias.id"))
    lote_id = Column(Integer, ForeignKey("lotes.id"))
    nombre = Column(String(100), nullable=False)
    codigo_barras = Column(String(50), unique=True)
    precio_unitario = Column(Float, nullable=False)
    stock = Column(Integer, default=0)
    stock_minimo = Column(Integer, default=5)
    fecha_registro = Column(DateTime, server_default=func.now())
    activo = Column(Boolean, default=True)
    
    empresa = relationship("Empresa", back_populates="productos")
    categoria = relationship("Categoria", back_populates="productos")
    lote = relationship("Lote", back_populates="productos")
    ventas = relationship("Venta", back_populates="producto")