from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.empresa import Empresa
from app.schemas.empresa import EmpresaCreate, EmpresaUpdate
from pydantic import ValidationError

router = APIRouter(prefix="/empresas", tags=["empresas"])

@router.get("/", response_class=HTMLResponse)
async def listar_empresas(request: Request, db: Session = Depends(get_db)):
    empresas = db.query(Empresa).filter(Empresa.activo == True).all()
    from app.main import templates
    return templates.TemplateResponse("empresas/listar.html", {
        "request": request,
        "empresas": empresas
    })

@router.get("/nueva", response_class=HTMLResponse)
async def nueva_empresa_form(request: Request):
    from app.main import templates
    return templates.TemplateResponse("empresas/nuevo.html", {
        "request": request,
        "errors": {},
        "form_data": {}
    })

@router.post("/crear")
async def crear_empresa(
    request: Request,
    nombre: str = Form(...),
    ruc: str = Form(...),
    direccion: str = Form(None),
    telefono: str = Form(None),
    email: str = Form(None),
    db: Session = Depends(get_db)
):
    errors = {}
    direccion_db = direccion.strip() if direccion and direccion.strip() else None
    telefono_db = telefono.strip() if telefono and telefono.strip() else None
    email_db = email.strip() if email and email.strip() else None

    # Validar que RUC no exista ya en la BD
    existing = db.query(Empresa).filter(Empresa.ruc == ruc, Empresa.activo == True).first()
    if existing:
        errors["ruc"] = "Este RUC ya está registrado para otra empresa activa."

    # Validar con Pydantic
    try:
        EmpresaCreate(
            nombre=nombre.strip(),
            ruc=ruc.strip(),
            direccion=direccion_db,
            telefono=telefono_db,
            email=email_db
        )
    except ValidationError as e:
        for error in e.errors():
            field = error['loc'][0]
            errors[field] = error['msg']

    if errors:
        from app.main import templates
        return templates.TemplateResponse("empresas/nuevo.html", {
            "request": request,
            "errors": errors,
            "form_data": {
                "nombre": nombre,
                "ruc": ruc,
                "direccion": direccion,
                "telefono": telefono,
                "email": email
            }
        })

    nueva = Empresa(
        nombre=nombre.strip(),
        ruc=ruc.strip(),
        direccion=direccion_db,
        telefono=telefono_db,
        email=email_db
    )
    db.add(nueva)
    db.commit()
    # Poner como empresa activa si no hay ninguna activa aún
    if not request.session.get("empresa_id"):
        request.session["empresa_id"] = nueva.id
    return RedirectResponse(url="/empresas/", status_code=303)

@router.get("/editar/{id}", response_class=HTMLResponse)
async def editar_empresa_form(id: int, request: Request, db: Session = Depends(get_db)):
    empresa = db.query(Empresa).filter(Empresa.id == id, Empresa.activo == True).first()
    if not empresa:
        raise HTTPException(status_code=404, detail="Empresa no encontrada")
    from app.main import templates
    return templates.TemplateResponse("empresas/editar.html", {
        "request": request,
        "empresa": empresa,
        "errors": {}
    })

@router.post("/actualizar/{id}")
async def actualizar_empresa(
    id: int,
    request: Request,
    nombre: str = Form(...),
    ruc: str = Form(...),
    direccion: str = Form(None),
    telefono: str = Form(None),
    email: str = Form(None),
    db: Session = Depends(get_db)
):
    empresa = db.query(Empresa).filter(Empresa.id == id, Empresa.activo == True).first()
    if not empresa:
        raise HTTPException(status_code=404, detail="Empresa no encontrada")

    errors = {}
    direccion_db = direccion.strip() if direccion and direccion.strip() else None
    telefono_db = telefono.strip() if telefono and telefono.strip() else None
    email_db = email.strip() if email and email.strip() else None

    # Validar que RUC no esté duplicado
    existing = db.query(Empresa).filter(Empresa.ruc == ruc, Empresa.id != id, Empresa.activo == True).first()
    if existing:
        errors["ruc"] = "Este RUC ya está registrado para otra empresa activa."

    # Validar con Pydantic
    try:
        EmpresaCreate(
            nombre=nombre.strip(),
            ruc=ruc.strip(),
            direccion=direccion_db,
            telefono=telefono_db,
            email=email_db
        )
    except ValidationError as e:
        for error in e.errors():
            field = error['loc'][0]
            errors[field] = error['msg']

    if errors:
        from app.main import templates
        return templates.TemplateResponse("empresas/editar.html", {
            "request": request,
            "empresa": empresa,
            "errors": errors
        })

    empresa.nombre = nombre.strip()
    empresa.ruc = ruc.strip()
    empresa.direccion = direccion_db
    empresa.telefono = telefono_db
    empresa.email = email_db
    db.commit()
    return RedirectResponse(url="/empresas/", status_code=303)

@router.get("/eliminar/{id}")
async def eliminar_empresa(id: int, request: Request, db: Session = Depends(get_db)):
    empresa = db.query(Empresa).filter(Empresa.id == id).first()
    if empresa:
        empresa.activo = False
        db.commit()
        # Si la empresa eliminada era la activa de la sesión, limpiar de la sesión
        if request.session.get("empresa_id") == id:
            request.session.pop("empresa_id", None)
    return RedirectResponse(url="/empresas/", status_code=303)

@router.get("/seleccionar/{id}")
async def seleccionar_empresa(id: int, request: Request, db: Session = Depends(get_db)):
    empresa = db.query(Empresa).filter(Empresa.id == id, Empresa.activo == True).first()
    if empresa:
        request.session["empresa_id"] = empresa.id
    return RedirectResponse(url=request.headers.get("referer", "/"), status_code=303)