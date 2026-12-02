"""Schemas Pydantic para la API. Separados de app/models.py (SQLAlchemy) a
propósito: la forma que necesita el frontend no siempre es la forma en que
se guarda en la base (ver categorias/warnings, que en la DB son texto
separado por "|" y acá salen como listas)."""

from __future__ import annotations

import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _split_pipe(value):
    if value is None:
        return []
    if isinstance(value, str):
        return [v for v in value.split("|") if v]
    return value


class FandomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str


class ShipOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str
    tipo: str | None = None


class PersonajeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str


class TagAdicionalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str


ESTADOS_LECTURA = {"leyendo", "leido", "abandonado", "pendiente"}


class LecturaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fic_id: int
    fecha_inicio: datetime.date | None = None
    fecha_fin: datetime.date | None = None
    estado: str
    es_relectura: bool


class LecturaCreate(BaseModel):
    fecha_inicio: datetime.date | None = None
    fecha_fin: datetime.date | None = None
    estado: str
    es_relectura: bool = False

    @field_validator("estado")
    @classmethod
    def _estado_valido(cls, v: str) -> str:
        if v not in ESTADOS_LECTURA:
            raise ValueError(f"estado debe ser uno de {sorted(ESTADOS_LECTURA)}")
        return v


class LecturaUpdate(BaseModel):
    fecha_inicio: datetime.date | None = None
    fecha_fin: datetime.date | None = None
    estado: str | None = None
    es_relectura: bool | None = None

    @field_validator("estado")
    @classmethod
    def _estado_valido(cls, v: str | None) -> str | None:
        if v is not None and v not in ESTADOS_LECTURA:
            raise ValueError(f"estado debe ser uno de {sorted(ESTADOS_LECTURA)}")
        return v


class DiaLecturaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fecha: datetime.date


class DiaLecturaCreate(BaseModel):
    # Si no mandás fecha, se marca hoy.
    fecha: datetime.date | None = None


class ResenaImagenOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    orden: int


class ResenaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fic_id: int
    rating: float
    texto: str | None = None
    contiene_spoilers: bool
    hizo_llorar: bool = False
    fecha: datetime.date
    imagenes: list[ResenaImagenOut] = []


class ResenaCreate(BaseModel):
    rating: float = Field(ge=1, le=5)
    texto: str | None = None
    contiene_spoilers: bool = False
    hizo_llorar: bool = False
    fecha: datetime.date | None = None


class ResenaUpdate(BaseModel):
    rating: float | None = Field(default=None, ge=1, le=5)
    texto: str | None = None
    contiene_spoilers: bool | None = None
    hizo_llorar: bool | None = None
    fecha: datetime.date | None = None


class EtiquetaPersonalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str


class EtiquetaPersonalCreate(BaseModel):
    nombre: str


class ColeccionResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str
    tipo: str


class FicListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ao3_id: str | None = None
    origen: str = "ao3"
    titulo: str
    autor: str
    url: str
    word_count: int
    chapters_published: int
    chapters_total: int | None = None
    complete: bool
    restricted: bool
    deleted_detected_at: datetime.datetime | None = None
    fandoms: list[FandomOut] = []
    ships: list[ShipOut] = []
    etiquetas_personales: list[EtiquetaPersonalOut] = []
    estado_actual: str | None = None
    nota_bookmark: str | None = None
    resena_texto: str | None = None
    summary: str | None = None


class ArchivoResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    formato: str
    tamano: int
    fecha_descarga: datetime.datetime


class FicDetail(FicListItem):
    autor_url: str | None = None
    rating: str | None = None
    idioma: str | None = None
    categorias: list[str] = []
    warnings: list[str] = []
    summary: str | None = None
    nota_bookmark: str | None = None
    fecha_publicacion: datetime.date | None = None
    fecha_actualizacion: datetime.date | None = None
    fecha_primer_import: datetime.datetime
    ultima_revision: datetime.datetime | None = None
    personajes: list[PersonajeOut] = []
    tags_adicionales: list[TagAdicionalOut] = []
    lecturas: list[LecturaOut] = []
    resenas: list[ResenaOut] = []
    archivos: list[ArchivoResumen] = []
    colecciones: list[ColeccionResumen] = []

    @field_validator("categorias", "warnings", mode="before")
    @classmethod
    def _split_pipe_fields(cls, v):
        return _split_pipe(v)


RATINGS_VALIDOS = {"General Audiences", "Teen And Up Audiences", "Mature", "Explicit", "Not Rated"}


class FicManualCreate(BaseModel):
    """Para cargar a mano un fic que no está en AO3 (otro sitio, un PDF que
    te pasaron, etc.) — ver POST /fics. No tiene ao3_id: no hay una obra en
    AO3 de la que el importador pueda volver a pedir sus datos, así que todo
    lo que no cargues acá se queda en blanco (y podés corregirlo después con
    PATCH /fics/{id})."""

    titulo: str = Field(min_length=1, max_length=500)
    autor: str = Field(min_length=1, max_length=255)
    url: str | None = Field(default=None, max_length=1000)
    fandoms: list[str] = []
    ships: list[str] = []
    word_count: int = Field(default=0, ge=0)
    chapters_published: int = Field(default=1, ge=1)
    chapters_total: int | None = Field(default=None, ge=1)
    complete: bool = False
    rating: str | None = None
    categorias: list[str] = []
    warnings: list[str] = []
    idioma: str | None = Field(default=None, max_length=60)
    summary: str | None = None

    @field_validator("rating")
    @classmethod
    def _rating_valido(cls, v: str | None) -> str | None:
        if v is not None and v not in RATINGS_VALIDOS:
            raise ValueError(f"rating debe ser uno de {sorted(RATINGS_VALIDOS)}")
        return v

    @field_validator("fandoms", "ships", "categorias", "warnings", mode="before")
    @classmethod
    def _limpiar_lista(cls, v):
        if v is None:
            return []
        return [s.strip() for s in v if s and s.strip()]


class FicManualUpdate(BaseModel):
    """Edición de un fic de origen manual. A diferencia de uno de AO3 (cuya
    metadata la pisa siempre el importador), acá sí dejamos editar todo —
    es la única forma de corregir un dato que cargaste mal, porque no hay
    ninguna página de AO3 contra la cual re-sincronizar."""

    titulo: str | None = Field(default=None, min_length=1, max_length=500)
    autor: str | None = Field(default=None, min_length=1, max_length=255)
    url: str | None = Field(default=None, max_length=1000)
    fandoms: list[str] | None = None
    ships: list[str] | None = None
    word_count: int | None = Field(default=None, ge=0)
    chapters_published: int | None = Field(default=None, ge=1)
    chapters_total: int | None = Field(default=None, ge=1)
    complete: bool | None = None
    rating: str | None = None
    categorias: list[str] | None = None
    warnings: list[str] | None = None
    idioma: str | None = Field(default=None, max_length=60)
    summary: str | None = None

    @field_validator("rating")
    @classmethod
    def _rating_valido(cls, v: str | None) -> str | None:
        if v is not None and v not in RATINGS_VALIDOS:
            raise ValueError(f"rating debe ser uno de {sorted(RATINGS_VALIDOS)}")
        return v

    @field_validator("fandoms", "ships", "categorias", "warnings", mode="before")
    @classmethod
    def _limpiar_lista(cls, v):
        if v is None:
            return None
        return [s.strip() for s in v if s and s.strip()]


class ListaFicOut(BaseModel):
    """Subset PÚBLICO de un fic para una lista de recomendaciones — a
    propósito no incluye nada de tu biblioteca personal (estado de lectura,
    notas de bookmark, etiquetas propias, colecciones): quien recibe el link
    no tiene tu token de acceso."""

    model_config = ConfigDict(from_attributes=True)
    # Expuesto a propósito: solo sirve para pedir la copia archivada de ESTE
    # fic puntual (ver /recomendaciones/{token}/fics/{id}/contenido) o para
    # elegir qué importar — no da acceso a nada fuera de esta lista.
    id: int
    titulo: str
    autor: str
    url: str
    summary: str | None = None
    rating: str | None = None
    idioma: str | None = None
    categorias: list[str] = []
    warnings: list[str] = []
    word_count: int
    chapters_published: int
    chapters_total: int | None = None
    complete: bool
    fandoms: list[FandomOut] = []
    ships: list[ShipOut] = []
    personajes: list[PersonajeOut] = []
    tags_adicionales: list[TagAdicionalOut] = []
    tiene_copia_html: bool = False

    @field_validator("categorias", "warnings", mode="before")
    @classmethod
    def _split_pipe_fields(cls, v):
        return _split_pipe(v)


class ListaRecomendadaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    token: str
    titulo: str | None = None
    nota: str | None = None
    creado_en: datetime.datetime
    cantidad_fics: int


class ListaRecomendadaDetalle(BaseModel):
    token: str
    titulo: str | None = None
    nota: str | None = None
    creado_en: datetime.datetime
    fics: list[ListaFicOut]


class ListaRecomendadaCreate(BaseModel):
    titulo: str | None = None
    nota: str | None = None
    fic_ids: list[int] = Field(min_length=1)


class ListaRecomendadaImportarRequest(BaseModel):
    fic_ids: list[int] = Field(min_length=1)


class ListaRecomendadaImportarResultado(BaseModel):
    importados: int
    ya_en_biblioteca: int


class ColeccionOut(BaseModel):
    id: int
    nombre: str
    descripcion: str | None = None
    color: str | None = None
    orden: int
    tipo: str
    cantidad_fics: int


class ColeccionCreate(BaseModel):
    nombre: str
    descripcion: str | None = None
    color: str | None = None
    orden: int = 0


class ColeccionUpdate(BaseModel):
    nombre: str | None = None
    descripcion: str | None = None
    color: str | None = None
    orden: int | None = None


class NovedadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fic_id: int
    tipo: str
    capitulos_publicados: int
    detectado_en: datetime.datetime
    leida: bool
    fic_titulo: str


class ArchivoOut(BaseModel):
    id: int
    fic_id: int
    formato: str
    ruta_local: str
    hash_sha256: str
    tamano: int
    fecha_descarga: datetime.datetime
    fic_titulo: str
    fic_url: str
    fic_deleted_detected_at: datetime.datetime | None = None
    existe_en_disco: bool = True


class ImportLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fecha: datetime.datetime
    tipo: str
    fics_nuevos: int
    fics_actualizados: int
    errores: int
    errores_detalle: str | None = None


class EmojiPersonalizadoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str
