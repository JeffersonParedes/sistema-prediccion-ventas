from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.lote import Lote
from app.models.empresa import Empresa
from app.schemas.lote import LoteCreate
from pydantic import ValidationError
from datetime import datetime, date

router = APIRouter(prefix="/lotes", tags=["lotes"])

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
async def listar_lotes(request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)
        
    lotes = db.query(Lote).filter(Lote.empresa_id == empresa_id, Lote.activo == True).all()
    from app.main import templates
    return templates.TemplateResponse("inventario/lotes/listar.html", {
        "request": request,
        "lotes": lotes
    })

@router.get("/nuevo", response_class=HTMLResponse)
async def nuevo_lote_form(request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)
        
    from app.main import templates
    return templates.TemplateResponse("inventario/lotes/nuevo.html", {
        "request": request,
        "errors": {},
        "form_data": {}
    })

@router.post("/crear")
async def crear_lote(
    request: Request,
    codigo: str = Form(...),
    fecha_caducidad: str = Form(None),
    proveedor: str = Form(None),
    costo_total: float = Form(None),
    db: Session = Depends(get_db)
):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    errors = {}
    proveedor_db = proveedor.strip() if proveedor and proveedor.strip() else None
    
    f_cad = None
    if fecha_caducidad and fecha_caducidad.strip():
        try:
            f_cad = datetime.strptime(fecha_caducidad.strip(), "%Y-%m-%d").date()
        except ValueError:
            errors["fecha_caducidad"] = "Formato de fecha inválido (debe ser AAAA-MM-DD)"

    # Validar que no exista un lote con el mismo código en esta empresa
    existing = db.query(Lote).filter(
        Lote.empresa_id == empresa_id,
        Lote.codigo == codigo.strip(),
        Lote.activo == True
    ).first()
    if existing:
        errors["codigo"] = "Ya existe un lote activo con este código para esta empresa."

    try:
        LoteCreate(
            codigo=codigo.strip(),
            fecha_caducidad=f_cad,
            proveedor=proveedor_db,
            costo_total=costo_total,
            empresa_id=empresa_id
        )
    except ValidationError as e:
        for error in e.errors():
            field = error['loc'][0]
            errors[field] = error['msg']

    if errors:
        from app.main import templates
        return templates.TemplateResponse("inventario/lotes/nuevo.html", {
            "request": request,
            "errors": errors,
            "form_data": {
                "codigo": codigo,
                "fecha_caducidad": fecha_caducidad,
                "proveedor": proveedor,
                "costo_total": costo_total
            }
        })

    nuevo = Lote(
        empresa_id=empresa_id,
        codigo=codigo.strip(),
        fecha_caducidad=f_cad,
        proveedor=proveedor_db,
        costo_total=costo_total
    )
    db.add(nuevo)
    db.commit()
    return RedirectResponse(url="/lotes/", status_code=303)

@router.get("/editar/{id}", response_class=HTMLResponse)
async def editar_lote_form(id: int, request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    lote = db.query(Lote).filter(
        Lote.id == id,
        Lote.empresa_id == empresa_id,
        Lote.activo == True
    ).first()
    if not lote:
        raise HTTPException(status_code=404, detail="Lote no encontrado")

    from app.main import templates
    return templates.TemplateResponse("inventario/lotes/editar.html", {
        "request": request,
        "lote": lote,
        "errors": {}
    })

@router.post("/actualizar/{id}")
async def actualizar_lote(
    id: int,
    request: Request,
    codigo: str = Form(...),
    fecha_caducidad: str = Form(None),
    proveedor: str = Form(None),
    costo_total: float = Form(None),
    db: Session = Depends(get_db)
):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    lote = db.query(Lote).filter(
        Lote.id == id,
        Lote.empresa_id == empresa_id,
        Lote.activo == True
    ).first()
    if not lote:
        raise HTTPException(status_code=404, detail="Lote no encontrado")

    errors = {}
    proveedor_db = proveedor.strip() if proveedor and proveedor.strip() else None
    
    f_cad = None
    if fecha_caducidad and fecha_caducidad.strip():
        try:
            f_cad = datetime.strptime(fecha_caducidad.strip(), "%Y-%m-%d").date()
        except ValueError:
            errors["fecha_caducidad"] = "Formato de fecha inválido (debe ser AAAA-MM-DD)"

    existing = db.query(Lote).filter(
        Lote.empresa_id == empresa_id,
        Lote.codigo == codigo.strip(),
        Lote.id != id,
        Lote.activo == True
    ).first()
    if existing:
        errors["codigo"] = "Ya existe otro lote activo con este código para esta empresa."

    try:
        LoteCreate(
            codigo=codigo.strip(),
            fecha_caducidad=f_cad,
            proveedor=proveedor_db,
            costo_total=costo_total,
            empresa_id=empresa_id
        )
    except ValidationError as e:
        for error in e.errors():
            field = error['loc'][0]
            errors[field] = error['msg']

    if errors:
        from app.main import templates
        return templates.TemplateResponse("inventario/lotes/editar.html", {
            "request": request,
            "lote": lote,
            "errors": errors
        })

    lote.codigo = codigo.strip()
    lote.fecha_caducidad = f_cad
    lote.proveedor = proveedor_db
    lote.costo_total = costo_total
    db.commit()
    return RedirectResponse(url="/lotes/", status_code=303)

@router.get("/eliminar/{id}")
async def eliminar_lote(id: int, request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    lote = db.query(Lote).filter(
        Lote.id == id,
        Lote.empresa_id == empresa_id
    ).first()
    if lote:
        lote.activo = False
        db.commit()
    return RedirectResponse(url="/lotes/", status_code=303)