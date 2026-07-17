from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.venta import Venta
from app.models.empresa import Empresa
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression

router = APIRouter(prefix="/prediccion", tags=["prediccion"])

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
async def prediccion_form(request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)
        
    from app.main import templates
    return templates.TemplateResponse("prediccion/index.html", {"request": request})

@router.post("/calcular")
async def calcular_prediccion(
    request: Request,
    dias: int = Form(30),
    db: Session = Depends(get_db)
):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)
        
    ventas = db.query(Venta).filter(Venta.empresa_id == empresa_id).all()
    
    if len(ventas) < 2:
        from app.main import templates
        return templates.TemplateResponse("prediccion/index.html", {
            "request": request,
            "error": "Se necesitan al menos 2 ventas para hacer una predicción"
        })
    
    # Preparar datos para predicción
    datos = []
    for v in ventas:
        datos.append({
            'fecha': v.fecha,
            'total': v.total
        })
    
    df = pd.DataFrame(datos)
    df['fecha'] = pd.to_datetime(df['fecha'])
    df['dias'] = (df['fecha'] - df['fecha'].min()).dt.days
    
    # Agrupar por día
    ventas_diarias = df.groupby('dias')['total'].sum().reset_index()
    
    if len(ventas_diarias) < 2:
        from app.main import templates
        return templates.TemplateResponse("prediccion/index.html", {
            "request": request,
            "error": "No hay suficientes datos diarios para la predicción"
        })
    
    # Entrenar modelo
    X = ventas_diarias[['dias']].values
    y = ventas_diarias['total'].values
    
    modelo = LinearRegression()
    modelo.fit(X, y)
    
    # Predecir
    ultimo_dia = ventas_diarias['dias'].max()
    dias_pred = np.array(range(ultimo_dia + 1, ultimo_dia + dias + 1)).reshape(-1, 1)
    predicciones = modelo.predict(dias_pred)
    
    from app.main import templates
    return templates.TemplateResponse("prediccion/resultados.html", {
        "request": request,
        "dias": dias,
        "predicciones": predicciones[:10].tolist(),
        "total_prediccion": np.sum(predicciones),
        "promedio_prediccion": np.mean(predicciones)
    })