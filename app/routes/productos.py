from fastapi import APIRouter, Depends, Request, Form, HTTPException, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.producto import Producto
from app.models.categoria import Categoria
from app.models.lote import Lote
from app.models.empresa import Empresa
from app.schemas.producto import ProductoCreate
from pydantic import ValidationError
from typing import Optional

router = APIRouter(prefix="/productos", tags=["productos"])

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
async def listar_productos(
    request: Request,
    categoria_id: Optional[int] = Query(None),
    lote_id: Optional[int] = Query(None),
    nombre: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)
        
    query = db.query(Producto).filter(Producto.empresa_id == empresa_id, Producto.activo == True)
    
    if categoria_id:
        query = query.filter(Producto.categoria_id == categoria_id)
    if lote_id:
        query = query.filter(Producto.lote_id == lote_id)
    if nombre and nombre.strip():
        query = query.filter(Producto.nombre.ilike(f"%{nombre.strip()}%"))
        
    productos = query.all()
    
    # Obtener categorías y lotes para los filtros de búsqueda
    categorias = db.query(Categoria).filter(Categoria.empresa_id == empresa_id).all()
    lotes = db.query(Lote).filter(Lote.empresa_id == empresa_id, Lote.activo == True).all()
    
    from app.main import templates
    return templates.TemplateResponse("inventario/productos/listar.html", {
        "request": request,
        "productos": productos,
        "categorias": categorias,
        "lotes": lotes,
        "filtro_categoria_id": categoria_id,
        "filtro_lote_id": lote_id,
        "filtro_nombre": nombre or ""
    })

@router.get("/nuevo", response_class=HTMLResponse)
async def nuevo_producto_form(request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)
        
    categorias = db.query(Categoria).filter(Categoria.empresa_id == empresa_id).all()
    lotes = db.query(Lote).filter(Lote.empresa_id == empresa_id, Lote.activo == True).all()
    
    from app.main import templates
    return templates.TemplateResponse("inventario/productos/nuevo.html", {
        "request": request,
        "categorias": categorias,
        "lotes": lotes,
        "errors": {},
        "form_data": {}
    })

@router.post("/crear")
async def crear_producto(
    request: Request,
    nombre: str = Form(...),
    codigo_barras: str = Form(None),
    precio_unitario: float = Form(...),
    stock: int = Form(...),
    stock_minimo: int = Form(...),
    categoria_id: int = Form(...),
    lote_id: int = Form(...),
    db: Session = Depends(get_db)
):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    errors = {}
    codigo_barras_db = codigo_barras.strip() if codigo_barras and codigo_barras.strip() else None

    # Validar duplicado de código de barras
    if codigo_barras_db:
        existing = db.query(Producto).filter(Producto.codigo_barras == codigo_barras_db, Producto.activo == True).first()
        if existing:
            errors["codigo_barras"] = "Este código de barras ya está registrado."

    # Validar relaciones
    cat = db.query(Categoria).filter(Categoria.id == categoria_id, Categoria.empresa_id == empresa_id).first()
    if not cat:
        errors["categoria_id"] = "Categoría inválida para la empresa activa."
        
    lot = db.query(Lote).filter(Lote.id == lote_id, Lote.empresa_id == empresa_id, Lote.activo == True).first()
    if not lot:
        errors["lote_id"] = "Lote inválido para la empresa activa."

    try:
        ProductoCreate(
            nombre=nombre.strip(),
            codigo_barras=codigo_barras_db,
            precio_unitario=precio_unitario,
            stock=stock,
            stock_minimo=stock_minimo,
            empresa_id=empresa_id,
            categoria_id=categoria_id,
            lote_id=lote_id
        )
    except ValidationError as e:
        for error in e.errors():
            field = error['loc'][0]
            errors[field] = error['msg']

    if errors:
        categorias = db.query(Categoria).filter(Categoria.empresa_id == empresa_id).all()
        lotes = db.query(Lote).filter(Lote.empresa_id == empresa_id, Lote.activo == True).all()
        from app.main import templates
        return templates.TemplateResponse("inventario/productos/nuevo.html", {
            "request": request,
            "categorias": categorias,
            "lotes": lotes,
            "errors": errors,
            "form_data": {
                "nombre": nombre,
                "codigo_barras": codigo_barras,
                "precio_unitario": precio_unitario,
                "stock": stock,
                "stock_minimo": stock_minimo,
                "categoria_id": categoria_id,
                "lote_id": lote_id
            }
        })

    nuevo = Producto(
        empresa_id=empresa_id,
        categoria_id=categoria_id,
        lote_id=lote_id,
        nombre=nombre.strip(),
        codigo_barras=codigo_barras_db,
        precio_unitario=precio_unitario,
        stock=stock,
        stock_minimo=stock_minimo
    )
    db.add(nuevo)
    db.commit()
    return RedirectResponse(url="/productos/", status_code=303)

@router.get("/editar/{id}", response_class=HTMLResponse)
async def editar_producto_form(id: int, request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    producto = db.query(Producto).filter(
        Producto.id == id,
        Producto.empresa_id == empresa_id,
        Producto.activo == True
    ).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    categorias = db.query(Categoria).filter(Categoria.empresa_id == empresa_id).all()
    lotes = db.query(Lote).filter(Lote.empresa_id == empresa_id, Lote.activo == True).all()

    from app.main import templates
    return templates.TemplateResponse("inventario/productos/editar.html", {
        "request": request,
        "producto": producto,
        "categorias": categorias,
        "lotes": lotes,
        "errors": {}
    })

@router.post("/actualizar/{id}")
async def actualizar_producto(
    id: int,
    request: Request,
    nombre: str = Form(...),
    codigo_barras: str = Form(None),
    precio_unitario: float = Form(...),
    stock: int = Form(...),
    stock_minimo: int = Form(...),
    categoria_id: int = Form(...),
    lote_id: int = Form(...),
    db: Session = Depends(get_db)
):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    producto = db.query(Producto).filter(
        Producto.id == id,
        Producto.empresa_id == empresa_id,
        Producto.activo == True
    ).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    errors = {}
    codigo_barras_db = codigo_barras.strip() if codigo_barras and codigo_barras.strip() else None

    # Validar duplicado de código de barras
    if codigo_barras_db:
        existing = db.query(Producto).filter(
            Producto.codigo_barras == codigo_barras_db,
            Producto.id != id,
            Producto.activo == True
        ).first()
        if existing:
            errors["codigo_barras"] = "Este código de barras ya está registrado."

    # Validar relaciones
    cat = db.query(Categoria).filter(Categoria.id == categoria_id, Categoria.empresa_id == empresa_id).first()
    if not cat:
        errors["categoria_id"] = "Categoría inválida para la empresa activa."
        
    lot = db.query(Lote).filter(Lote.id == lote_id, Lote.empresa_id == empresa_id, Lote.activo == True).first()
    if not lot:
        errors["lote_id"] = "Lote inválido para la empresa activa."

    try:
        ProductoCreate(
            nombre=nombre.strip(),
            codigo_barras=codigo_barras_db,
            precio_unitario=precio_unitario,
            stock=stock,
            stock_minimo=stock_minimo,
            empresa_id=empresa_id,
            categoria_id=categoria_id,
            lote_id=lote_id
        )
    except ValidationError as e:
        for error in e.errors():
            field = error['loc'][0]
            errors[field] = error['msg']

    if errors:
        categorias = db.query(Categoria).filter(Categoria.empresa_id == empresa_id).all()
        lotes = db.query(Lote).filter(Lote.empresa_id == empresa_id, Lote.activo == True).all()
        from app.main import templates
        return templates.TemplateResponse("inventario/productos/editar.html", {
            "request": request,
            "producto": producto,
            "categorias": categorias,
            "lotes": lotes,
            "errors": errors
        })

    producto.nombre = nombre.strip()
    producto.codigo_barras = codigo_barras_db
    producto.precio_unitario = precio_unitario
    producto.stock = stock
    producto.stock_minimo = stock_minimo
    producto.categoria_id = categoria_id
    producto.lote_id = lote_id
    db.commit()
    return RedirectResponse(url="/productos/", status_code=303)

@router.get("/eliminar/{id}")
async def eliminar_producto(id: int, request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    producto = db.query(Producto).filter(
        Producto.id == id,
        Producto.empresa_id == empresa_id
    ).first()
    if producto:
        producto.activo = False
        db.commit()
    return RedirectResponse(url="/productos/", status_code=303)

@router.get("/detalle/{id}", response_class=HTMLResponse)
async def detalle_producto(id: int, request: Request, db: Session = Depends(get_db)):
    empresa_id = get_empresa_activa_id(request, db)
    if not empresa_id:
        return RedirectResponse(url="/empresas/nueva", status_code=303)

    producto = db.query(Producto).filter(
        Producto.id == id,
        Producto.empresa_id == empresa_id,
        Producto.activo == True
    ).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    from app.main import templates
    return templates.TemplateResponse("inventario/productos/detalle.html", {
        "request": request,
        "producto": producto
    })