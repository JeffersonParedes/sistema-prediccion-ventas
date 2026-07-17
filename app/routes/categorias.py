from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.categoria import Categoria
from app.models.empresa import Empresa
from app.schemas.categoria import CategoriaCreate
from pydantic import ValidationError

router = APIRouter(prefix="/categorias", tags=["categorias"])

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
async def listar_categorias(request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)
    
    categorias = db.query(Categoria).filter(Categoria.empresa_id == empresa_id).all()
    
    from app.main import templates
    return templates.TemplateResponse("inventario/categorias/listar.html", {
        "request": request,
        "categorias": categorias
    })

@router.get("/nueva", response_class=HTMLResponse)
async def nueva_categoria_form(request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)
        
    from app.main import templates
    return templates.TemplateResponse("inventario/categorias/nuevo.html", {
        "request": request,
        "errors": {},
        "form_data": {}
    })

@router.post("/crear")
async def crear_categoria(
    request: Request,
    nombre: str = Form(...),
    descripcion: str = Form(None),
    db: Session = Depends(get_db)
):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    errors = {}
    descripcion_db = descripcion.strip() if descripcion and descripcion.strip() else None

    # Validar duplicados por nombre en la misma empresa
    existing = db.query(Categoria).filter(
        Categoria.empresa_id == empresa_id,
        Categoria.nombre == nombre.strip()
    ).first()
    if existing:
        errors["nombre"] = "Ya existe una categoría con este nombre en esta empresa."

    try:
        CategoriaCreate(
            nombre=nombre.strip(),
            descripcion=descripcion_db,
            empresa_id=empresa_id
        )
    except ValidationError as e:
        for error in e.errors():
            field = error['loc'][0]
            errors[field] = error['msg']

    if errors:
        from app.main import templates
        return templates.TemplateResponse("inventario/categorias/nuevo.html", {
            "request": request,
            "errors": errors,
            "form_data": {
                "nombre": nombre,
                "descripcion": descripcion
            }
        })

    nueva = Categoria(
        empresa_id=empresa_id,
        nombre=nombre.strip(),
        descripcion=descripcion_db
    )
    db.add(nueva)
    db.commit()
    return RedirectResponse(url="/categorias/", status_code=303)

@router.get("/editar/{id}", response_class=HTMLResponse)
async def editar_categoria_form(id: int, request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    categoria = db.query(Categoria).filter(
        Categoria.id == id,
        Categoria.empresa_id == empresa_id
    ).first()
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")

    from app.main import templates
    return templates.TemplateResponse("inventario/categorias/editar.html", {
        "request": request,
        "categoria": categoria,
        "errors": {}
    })

@router.post("/actualizar/{id}")
async def actualizar_categoria(
    id: int,
    request: Request,
    nombre: str = Form(...),
    descripcion: str = Form(None),
    db: Session = Depends(get_db)
):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    categoria = db.query(Categoria).filter(
        Categoria.id == id,
        Categoria.empresa_id == empresa_id
    ).first()
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")

    errors = {}
    descripcion_db = descripcion.strip() if descripcion and descripcion.strip() else None

    # Validar duplicados por nombre en la misma empresa
    existing = db.query(Categoria).filter(
        Categoria.empresa_id == empresa_id,
        Categoria.nombre == nombre.strip(),
        Categoria.id != id
    ).first()
    if existing:
        errors["nombre"] = "Ya existe otra categoría con este nombre en esta empresa."

    try:
        CategoriaCreate(
            nombre=nombre.strip(),
            descripcion=descripcion_db,
            empresa_id=empresa_id
        )
    except ValidationError as e:
        for error in e.errors():
            field = error['loc'][0]
            errors[field] = error['msg']

    if errors:
        from app.main import templates
        return templates.TemplateResponse("inventario/categorias/editar.html", {
            "request": request,
            "categoria": categoria,
            "errors": errors
        })

    categoria.nombre = nombre.strip()
    categoria.descripcion = descripcion_db
    db.commit()
    return RedirectResponse(url="/categorias/", status_code=303)

@router.get("/eliminar/{id}")
async def eliminar_categoria(id: int, request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    categoria = db.query(Categoria).filter(
        Categoria.id == id,
        Categoria.empresa_id == empresa_id
    ).first()
    if categoria:
        db.delete(categoria)
        db.commit()
    return RedirectResponse(url="/categorias/", status_code=303)