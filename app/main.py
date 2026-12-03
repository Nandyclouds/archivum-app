"""App FastAPI.

Dev (con hot-reload del backend, frontend aparte con `npm run dev`):
    uvicorn app.main:app --reload

Para usar desde el celular (Tailscale/misma WiFi), servir todo desde acá:
    1. cd frontend && npm run build
    2. uvicorn app.main:app --host 0.0.0.0 --port 8000
    3. entrar desde el celular a http://<tu-ip-o-nombre-tailscale>:8000

Toda la API vive bajo /api — a propósito, para que nunca colisione con una
ruta de React Router. Sin el prefijo, /fics/14 sería AMBIGUO: ¿la pantalla
del fic en el frontend, o el endpoint JSON del backend? Con rutas de backend
registradas antes que el catch-all del SPA, el backend siempre ganaba, así
que entrar directo a /fics/14 (recargar la página, o Android reabriendo la
app en esa URL) mostraba el JSON crudo en vez de la app. Bug real.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routers import (
    ao3_import,
    archivos,
    auth,
    colecciones,
    emojis,
    etiquetas,
    fics,
    import_log,
    masivo,
    novedades,
    perfil,
    recomendaciones,
    stats,
    sync,
)
from app.auth import resolver_cuenta_por_token
from app.config import settings
from app.control_db import ControlBase, ControlSessionLocal, control_engine
from app.control_models import Cuenta, Invitacion, Sesion  # noqa: F401 — registran las tablas en ControlBase
from app.database import nueva_sesion_para_cuenta
from app.models import ListaRecomendada

app = FastAPI(title="Archivum API", version="0.1.0")

# Tablas de cuentas/invitaciones/sesiones: esquema chico y estable, sin
# migraciones propias por ahora (a diferencia de la base de cada cuenta,
# que sí usa Alembic — ver migrations/).
ControlBase.metadata.create_all(control_engine)

# CORS abierto a propósito: el control de acceso real es el login (ver
# abajo), no CORS.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Cuenta fija que se usa cuando no hay login real (ver más abajo) — mismo
# comportamiento que tenía el ARCHIVUM_AUTH_TOKEN vacío antes de que
# existieran las cuentas: todo pega contra una única biblioteca.
_CUENTA_UNICA = SimpleNamespace(
    id=1,
    es_admin=True,
    email="cuenta-unica@archivum.local",
    ao3_username=None,
    ao3_password_encriptada=None,
    ao3_session_cookie_encriptada=None,
)

# Rutas /api que no piden ningún token: health check, y login/registro (que
# por definición corren antes de tener una sesión).
_RUTAS_PUBLICAS = {"/api/health", "/api/auth/login", "/api/auth/registro"}

# Rutas que habla el workflow de GitHub Actions (nunca el frontend): piden
# ARCHIVUM_SYNC_SECRET por header en vez del token de usuario. Ver
# app/api/routers/sync.py.
_RUTAS_SYNC_POR_CUENTA = {
    "/api/sync/known-ids",
    "/api/sync/ingest-fic",
    "/api/sync/ingest-epub",
    "/api/sync/incompletos",
    "/api/sync/credenciales-ao3",
    "/api/sync/notificar-novedades",
}
# Esta no es de una cuenta en particular: lista todas, para la corrida
# diaria programada (ver .github/workflows/ao3-sync.yml).
_RUTAS_SYNC_GLOBALES = {"/api/sync/cuentas-activas"}


def _resolver_cuenta_por_token_de_lista(token: str) -> Cuenta | None:
    """A qué cuenta pertenece una lista de recomendaciones, buscando por su
    token público (ver app/api/routers/recomendaciones.py — ListaRecomendada
    vive en la base de cada cuenta, no en la de control, así que no hay
    forma más directa de saberlo). Son pocas cuentas, así que recorrerlas
    todas es aceptable."""
    with ControlSessionLocal() as control_db:
        cuentas = control_db.query(Cuenta).filter(Cuenta.activa.is_(True)).all()
        for cuenta in cuentas:
            db = nueva_sesion_para_cuenta(cuenta.id)
            try:
                existe = db.query(ListaRecomendada).filter_by(token=token).first() is not None
            finally:
                db.close()
            if existe:
                return cuenta
    return None


@app.middleware("http")
async def exigir_token(request: Request, call_next):
    """Controla acceso a /api/* y deja la cuenta resuelta en
    request.state.cuenta para el resto de las dependencias (ver
    app/database.py, app/auth.py).

    ARCHIVUM_AUTH_TOKEN vacío (default local/tests) = sin login real, todo
    pega contra la misma cuenta única — así sigue funcionando el desarrollo
    local y la suite de tests sin tocarlos. Con un valor puesto (producción),
    el token tiene que resolver a una sesión real creada por /auth/login o
    /auth/registro.

    Acepta el token por header (llamadas normales del frontend) o por query
    param `?token=` (el link de "ver copia archivada" se abre directo en el
    navegador/otra app, sin forma de mandar headers custom).
    """
    path = request.url.path
    if request.method == "OPTIONS" or not path.startswith("/api") or path in _RUTAS_PUBLICAS:
        return await call_next(request)

    # Una lista de recomendaciones puntual (/api/recomendaciones/<token>, o
    # la copia archivada de uno de sus fics) es pública a propósito: es un
    # link para mandarle a alguien que no tiene (ni debería necesitar) una
    # cuenta. Sin el trailing slash no matchea /api/recomendaciones (el
    # listado completo, ese sí pide login). Igual hay que resolver de QUÉ
    # cuenta es (para que get_session abra la base correcta): el token no
    # viene de un login, así que se busca por el token mismo.
    if (
        request.method == "GET"
        and path.startswith("/api/recomendaciones/")
        and path != "/api/recomendaciones/"
    ):
        if not settings.archivum_auth_token:
            request.state.cuenta = _CUENTA_UNICA
            return await call_next(request)
        token_lista = path.removeprefix("/api/recomendaciones/").split("/", 1)[0]
        cuenta = _resolver_cuenta_por_token_de_lista(token_lista)
        if cuenta is None:
            return JSONResponse({"detail": "Lista no encontrada"}, status_code=404)
        request.state.cuenta = cuenta
        return await call_next(request)

    if path in _RUTAS_SYNC_GLOBALES:
        secret = request.headers.get("x-sync-secret")
        if not settings.archivum_sync_secret or secret != settings.archivum_sync_secret:
            return JSONResponse({"detail": "No autorizado"}, status_code=401)
        return await call_next(request)

    if path in _RUTAS_SYNC_POR_CUENTA:
        secret = request.headers.get("x-sync-secret")
        if not settings.archivum_sync_secret or secret != settings.archivum_sync_secret:
            return JSONResponse({"detail": "No autorizado"}, status_code=401)
        cuenta_id = request.query_params.get("cuenta_id")
        if not cuenta_id or not cuenta_id.isdigit():
            return JSONResponse({"detail": "Falta cuenta_id"}, status_code=400)
        with ControlSessionLocal() as db:
            cuenta = db.get(Cuenta, int(cuenta_id))
        if cuenta is None or not cuenta.activa:
            return JSONResponse({"detail": "No autorizado"}, status_code=401)
        request.state.cuenta = cuenta
        return await call_next(request)

    if not settings.archivum_auth_token:
        request.state.cuenta = _CUENTA_UNICA
        return await call_next(request)

    token = request.headers.get("x-archivum-token") or request.query_params.get("token")
    with ControlSessionLocal() as db:
        cuenta = resolver_cuenta_por_token(db, token)
    if cuenta is None:
        return JSONResponse({"detail": "No autorizado"}, status_code=401)
    request.state.cuenta = cuenta
    return await call_next(request)


@app.middleware("http")
async def sin_cache_en_api(request: Request, call_next):
    """Evita que el navegador (sobre todo Chrome en Android) sirva una
    respuesta de /api vieja desde su caché HTTP para la misma URL, en vez de
    pedirla de nuevo — causaba que stats/gráficos mostraran datos que ya
    habían cambiado en el server hasta hacer un hard refresh.
    """
    response = await call_next(request)
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    return response

app.include_router(fics.router, prefix="/api")
app.include_router(colecciones.router, prefix="/api")
app.include_router(stats.router, prefix="/api")
app.include_router(archivos.router, prefix="/api")
app.include_router(import_log.router, prefix="/api")
app.include_router(ao3_import.router, prefix="/api")
app.include_router(etiquetas.router, prefix="/api")
app.include_router(sync.router, prefix="/api")
app.include_router(perfil.router, prefix="/api")
app.include_router(novedades.router, prefix="/api")
app.include_router(recomendaciones.router, prefix="/api")
app.include_router(emojis.router, prefix="/api")
app.include_router(masivo.router, prefix="/api")
app.include_router(auth.router, prefix="/api")


@app.get("/api/health", tags=["health"])
def health():
    return {"status": "ok"}


FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"

if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="frontend-assets")

    # Sin esto, un deploy nuevo puede no notarse del lado del cliente: los
    # archivos bajo /assets llevan el hash del contenido en el nombre (los
    # genera Vite así), así que esos se pueden cachear para siempre — un
    # build nuevo simplemente pide otro nombre de archivo. Todo lo demás acá
    # (index.html, sw.js, manifest.webmanifest, workbox-*.js) NO tiene hash
    # en el nombre, así que tiene que pedirse siempre de nuevo: si el
    # navegador o la PWA lo cachea, se queda mostrando la versión vieja
    # aunque el servidor ya tenga la nueva (pasó en la práctica).
    @app.middleware("http")
    async def _cache_control_estaticos(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/assets/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        elif not request.url.path.startswith("/api"):
            response.headers["Cache-Control"] = "no-cache"
        return response

    # Catch-all al final: cualquier ruta que no sea /api ni un asset conocido
    # (manifest, iconos, service worker) cae a index.html para que React
    # Router la resuelva del lado del cliente. Tiene que ser la ÚLTIMA ruta
    # registrada — si no, se comería las rutas de la API.
    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        candidato = FRONTEND_DIST / full_path
        if full_path and candidato.is_file():
            return FileResponse(candidato)
        return FileResponse(FRONTEND_DIST / "index.html")
