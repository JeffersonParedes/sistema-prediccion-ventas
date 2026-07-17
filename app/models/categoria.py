from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class Categoria(Base):
    __tablename__ = "categorias"
    
    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id", ondelete="CASCADE"))
    nombre = Column(String(50), nullable=False)
    descripcion = Column(Text)
    fecha_registro = Column(DateTime, server_default=func.now())
    
    empresa = relationship("Empresa", back_populates="categorias")
    productos = relationship("Producto", back_populates="categoria")