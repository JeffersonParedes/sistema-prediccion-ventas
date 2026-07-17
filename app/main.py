from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from app.database import engine, Base, SessionLocal
from app.models.empresa import Empresa
from app.routes import empresas, categorias, lotes, productos, ventas, predicciones, analisis
import os
from dotenv import load_dotenv

load_dotenv()

# Crear tablas en la base de datos
Base.metadata.create_all(bind=engine)

# Inicializar FastAPI
app = FastAPI(
    title=os.getenv("APP_NAME", "Sistema Predicción Ventas"),
    version=os.getenv("APP_VERSION", "1.0.0")
)

# Configurar cookies firmadas de sesión
app.add_middleware(
    SessionMiddleware, 
    secret_key=os.getenv("SESSION_SECRET", "sistema_prediccion_ventas_secret_key_2026")
)

# Configurar archivos estáticos
app.mount("/static", StaticFiles(directory="static"), name="static")

# Context Processor global para inyectar empresa activa y la lista de empresas en todos los templates
def global_context(request: Request):
    db = SessionLocal()
    try:
        # Obtener todas las empresas activas
        todas_empresas = db.query(Empresa).filter(Empresa.activo == True).all()
        
        # Obtener ID de la empresa seleccionada en sesión
        empresa_id = request.session.get("empresa_id")
        empresa_activa = None
        
        if empresa_id:
            empresa_activa = db.query(Empresa).filter(Empresa.id == empresa_id, Empresa.activo == True).first()
            
        # Si no hay empresa activa en sesión (o fue eliminada), tomamos la primera disponible
        if not empresa_activa and todas_empresas:
            empresa_activa = todas_empresas[0]
            request.session["empresa_id"] = empresa_activa.id
            
        return {
            "empresa_activa": empresa_activa,
            "todas_empresas": todas_empresas
        }
    finally:
        db.close()

# Configurar plantillas Jinja2
class CustomJinja2Templates(Jinja2Templates):
    def TemplateResponse(self, request, name=None, context=None, *args, **kwargs):
        if isinstance(request, str):
            actual_name = request
            actual_context = name if isinstance(name, dict) else (context or {})
            actual_request = actual_context.get("request")
            return super().TemplateResponse(
                request=actual_request,
                name=actual_name,
                context=actual_context,
                *args,
                **kwargs
            )
        return super().TemplateResponse(request, name, context, *args, **kwargs)

templates = CustomJinja2Templates(directory="templates", context_processors=[global_context])


# ===== RUTA PRINCIPAL =====
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# ===== RUTA INVENTARIO (MENÚ INTERMEDIO) =====
@app.get("/inventario", response_class=HTMLResponse)
async def inventario(request: Request):
    return templates.TemplateResponse("inventario/index.html", {"request": request})

# ===== REGISTRO DE ROUTERS =====
app.include_router(empresas.router)
app.include_router(categorias.router)
app.include_router(lotes.router)
app.include_router(productos.router)
app.include_router(ventas.router)
app.include_router(predicciones.router)
app.include_router(analisis.router)

# ===== RUTA DE PRUEBA =====
@app.get("/test")
async def test():
    return {"message": "¡La API funciona correctamente!"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
    