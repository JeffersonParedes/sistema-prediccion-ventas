from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.venta import Venta
from app.models.empresa import Empresa
import numpy as np
import pandas as pd

router = APIRouter(prefix="/analisis", tags=["analisis"])

def get_empresa_activa_id(request: Request, db: Session):
    empresa_id = request.session.get("empresa_id")
    if not empresa_id:
        empresa = db.query(Empresa).filter(Empresa.activo == True).first()
        if empresa:
            request.session["empresa_id"] = empresa.id
            return empresa.id
        return None
    return empresa_id

@router.get("/", response_class=HTMLResponse)
async def analisis_datos(request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)
        
    ventas = db.query(Venta).filter(Venta.empresa_id == empresa_id).all()
    
    if not ventas:
        from app.main import templates
        return templates.TemplateResponse("analisis/index.html", {
            "request": request,
            "mensaje": "No hay datos para analizar"
        })
    
    # Análisis con NumPy
    totales = np.array([v.total for v in ventas])
    
    estadisticas = {
        'media': np.mean(totales),
        'mediana': np.median(totales),
        'desviacion': np.std(totales),
        'varianza': np.var(totales),
        'minimo': np.min(totales),
        'maximo': np.max(totales),
        'suma_total': np.sum(totales),
        'num_ventas': len(ventas)
    }
    
    # Análisis con Pandas
    df = pd.DataFrame([
        {'fecha': v.fecha, 'producto_id': v.producto_id, 'total': v.total}
        for v in ventas
    ])
    
    from app.main import templates
    return templates.TemplateResponse("analisis/index.html", {
        "request": request,
        "estadisticas": estadisticas,
        "num_ventas": len(ventas)
    })