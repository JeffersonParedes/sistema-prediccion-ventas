from sqlalchemy import Column, Integer, String, DateTime, Date, Float, Boolean, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class Lote(Base):
    __tablename__ = "lotes"
    
    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id", ondelete="CASCADE"))
    codigo = Column(String(50), nullable=False)
    fecha_ingreso = Column(DateTime, server_default=func.now())
    fecha_caducidad = Column(Date)
    proveedor = Column(String(100))
    costo_total = Column(Float)
    activo = Column(Boolean, default=True)
    
    empresa = relationship("Empresa", back_populates="lotes")
    productos = relationship("Producto", back_populates="lote")
    
    @property
    def dias_para_caducar(self):
        from datetime import date
        if self.fecha_caducidad:
            # Si self.fecha_caducidad es datetime.datetime o datetime.date
            f_cad = self.fecha_caducidad
            if not isinstance(f_cad, date):
                f_cad = f_cad.date()
            return (f_cad - date.today()).days
        return None