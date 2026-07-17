from fastapi import APIRouter, Depends, Request, Form, HTTPException, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.venta import Venta
from app.models.producto import Producto
from app.models.empresa import Empresa
from app.schemas.venta import VentaCreate
from pydantic import ValidationError
from datetime import datetime, date, timedelta
from typing import Optional
from collections import defaultdict

router = APIRouter(prefix="/ventas", tags=["ventas"])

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
async def listar_ventas(
    request: Request,
    fecha_inicio: Optional[str] = Query(None),
    fecha_fin: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    query = db.query(Venta).filter(Venta.empresa_id == empresa_id)

    if fecha_inicio:
        try:
            f_ini = datetime.strptime(fecha_inicio, "%Y-%m-%d")
            query = query.filter(Venta.fecha >= f_ini)
        except ValueError:
            pass
            
    if fecha_fin:
        try:
            # Añadir 23:59:59 a la fecha fin para abarcar todo el día
            f_fin = datetime.strptime(fecha_fin, "%Y-%m-%d") + timedelta(days=1) - timedelta(seconds=1)
            query = query.filter(Venta.fecha <= f_fin)
        except ValueError:
            pass

    ventas = query.order_by(Venta.fecha.desc()).all()

    total_acumulado = sum(v.total for v in ventas)
    cantidad_acumulada = sum(v.cantidad for v in ventas)

    from app.main import templates
    return templates.TemplateResponse("ventas/listar.html", {
        "request": request,
        "ventas": ventas,
        "total_acumulado": total_acumulado,
        "cantidad_acumulada": cantidad_acumulada,
        "fecha_inicio": fecha_inicio or "",
        "fecha_fin": fecha_fin or ""
    })

@router.get("/nueva", response_class=HTMLResponse)
async def nueva_venta_form(
    request: Request,
    producto_id: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    # Solo mostrar productos que pertenezcan a la empresa y tengan stock disponible
    productos = db.query(Producto).filter(
        Producto.empresa_id == empresa_id,
        Producto.stock > 0,
        Producto.activo == True
    ).all()

    from app.main import templates
    return templates.TemplateResponse("ventas/nueva.html", {
        "request": request,
        "productos": productos,
        "preselected_producto_id": producto_id,
        "errors": {},
        "form_data": {"producto_id": producto_id}
    })

@router.post("/crear")
async def crear_venta(
    request: Request,
    producto_id: int = Form(...),
    cantidad: int = Form(...),
    db: Session = Depends(get_db)
):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    errors = {}
    
    # Obtener y validar producto bajo transacción
    producto = db.query(Producto).filter(
        Producto.id == producto_id,
        Producto.empresa_id == empresa_id,
        Producto.activo == True
    ).with_for_update().first() # Bloqueo transaccional de fila

    if not producto:
        errors["producto_id"] = "Producto no encontrado o no pertenece a esta empresa."
    elif producto.stock < cantidad:
        errors["cantidad"] = f"Stock insuficiente. Solo quedan {producto.stock} unidades disponibles."

    try:
        VentaCreate(producto_id=producto_id, cantidad=cantidad)
    except ValidationError as e:
        for error in e.errors():
            field = error['loc'][0]
            errors[field] = error['msg']

    if errors:
        productos = db.query(Producto).filter(
            Producto.empresa_id == empresa_id,
            Producto.stock > 0,
            Producto.activo == True
        ).all()
        from app.main import templates
        return templates.TemplateResponse("ventas/nueva.html", {
            "request": request,
            "productos": productos,
            "errors": errors,
            "form_data": {"producto_id": producto_id, "cantidad": cantidad}
        })

    # Realizar venta y descontar stock transaccional
    total_venta = cantidad * producto.precio_unitario
    nueva_venta = Venta(
        empresa_id=empresa_id,
        producto_id=producto_id,
        cantidad=cantidad,
        precio_unitario=producto.precio_unitario,
        total=total_venta
    )
    db.add(nueva_venta)
    producto.stock -= cantidad
    db.commit()

    return RedirectResponse(url="/ventas/", status_code=303)

@router.get("/detalle/{id}", response_class=HTMLResponse)
async def detalle_venta(id: int, request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    venta = db.query(Venta).filter(Venta.id == id, Venta.empresa_id == empresa_id).first()
    if not venta:
        raise HTTPException(status_code=404, detail="Venta no encontrada")

    from app.main import templates
    return templates.TemplateResponse("ventas/detalle.html", {
        "request": request,
        "venta": venta
    })

@router.get("/resumen", response_class=HTMLResponse)
async def resumen_ventas(request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    today = date.today()
    start_of_today = datetime.combine(today, datetime.min.time())
    start_of_week = start_of_today - timedelta(days=today.weekday())
    start_of_month = datetime(today.year, today.month, 1)

    # Consultar ventas por periodos
    ventas_hoy = db.query(Venta).filter(Venta.empresa_id == empresa_id, Venta.fecha >= start_of_today).all()
    ventas_semana = db.query(Venta).filter(Venta.empresa_id == empresa_id, Venta.fecha >= start_of_week).all()
    ventas_mes = db.query(Venta).filter(Venta.empresa_id == empresa_id, Venta.fecha >= start_of_month).all()
    todas_ventas = db.query(Venta).filter(Venta.empresa_id == empresa_id).all()

    total_hoy = sum(v.total for v in ventas_hoy)
    cant_hoy = sum(v.cantidad for v in ventas_hoy)

    total_semana = sum(v.total for v in ventas_semana)
    cant_semana = sum(v.cantidad for v in ventas_semana)

    total_mes = sum(v.total for v in ventas_mes)
    cant_mes = sum(v.cantidad for v in ventas_mes)

    # Calcular productos más vendidos
    productos_cantidad = defaultdict(int)
    productos_ingresos = defaultdict(float)
    
    for v in todas_ventas:
        nombre_prod = v.producto.nombre if v.producto else f"Producto #{v.producto_id}"
        productos_cantidad[nombre_prod] += v.cantidad
        productos_ingresos[nombre_prod] += v.total

    top_productos_unidades = sorted(productos_cantidad.items(), key=lambda x: x[1], reverse=True)[:5]
    top_productos_ingresos = sorted(productos_ingresos.items(), key=lambda x: x[1], reverse=True)[:5]

    from app.main import templates
    return templates.TemplateResponse("ventas/resumen.html", {
        "request": request,
        "total_hoy": total_hoy,
        "cant_hoy": cant_hoy,
        "total_semana": total_semana,
        "cant_semana": cant_semana,
        "total_mes": total_mes,
        "cant_mes": cant_mes,
        "top_productos_unidades": top_productos_unidades,
        "top_productos_ingresos": top_productos_ingresos,
        "total_ventas_historico": len(todas_ventas),
        "monto_historico": sum(v.total for v in todas_ventas)
    })