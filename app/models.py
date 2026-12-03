import datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


# --- Tablas de vocabulario y sus uniones many-to-many con fics ---


class Fandom(Base):
    __tablename__ = "fandoms"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(255), unique=True, index=True)

    fics: Mapped[list["Fic"]] = relationship(
        secondary="fic_fandoms", back_populates="fandoms"
    )


class Ship(Base):
    __tablename__ = "ships"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    # 'romantico' | 'platonico' | None si no se pudo inferir del tag (/ vs &)
    tipo: Mapped[str | None] = mapped_column(String(20), nullable=True)

    fics: Mapped[list["Fic"]] = relationship(
        secondary="fic_ships", back_populates="ships"
    )


class Personaje(Base):
    __tablename__ = "personajes"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(255), unique=True, index=True)

    fics: Mapped[list["Fic"]] = relationship(
        secondary="fic_personajes", back_populates="personajes"
    )


class TagAdicional(Base):
    __tablename__ = "tags_adicionales"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(255), unique=True, index=True)

    fics: Mapped[list["Fic"]] = relationship(
        secondary="fic_tags_adicionales", back_populates="tags_adicionales"
    )


class FicFandom(Base):
    __tablename__ = "fic_fandoms"

    fic_id: Mapped[int] = mapped_column(
        ForeignKey("fics.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    fandom_id: Mapped[int] = mapped_column(
        ForeignKey("fandoms.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class FicShip(Base):
    __tablename__ = "fic_ships"

    fic_id: Mapped[int] = mapped_column(
        ForeignKey("fics.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    ship_id: Mapped[int] = mapped_column(
        ForeignKey("ships.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class FicPersonaje(Base):
    __tablename__ = "fic_personajes"

    fic_id: Mapped[int] = mapped_column(
        ForeignKey("fics.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    personaje_id: Mapped[int] = mapped_column(
        ForeignKey("personajes.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class FicTagAdicional(Base):
    __tablename__ = "fic_tags_adicionales"

    fic_id: Mapped[int] = mapped_column(
        ForeignKey("fics.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    tag_id: Mapped[int] = mapped_column(
        ForeignKey("tags_adicionales.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )


class EtiquetaPersonal(Base):
    """Etiqueta propia de la usuaria, libre, sin tipo/color/orden — a
    diferencia de `Coleccion` (que es más una carpeta curada), esto es más
    parecido a una etiqueta de Gmail: rápida de poner, se filtra por ella,
    no organiza nada por sí sola."""

    __tablename__ = "etiquetas_personales"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True, index=True)

    fics: Mapped[list["Fic"]] = relationship(
        secondary="fic_etiquetas_personales", back_populates="etiquetas_personales"
    )


class FicEtiquetaPersonal(Base):
    __tablename__ = "fic_etiquetas_personales"

    fic_id: Mapped[int] = mapped_column(
        ForeignKey("fics.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    etiqueta_id: Mapped[int] = mapped_column(
        ForeignKey("etiquetas_personales.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )


# --- Entidad principal ---


class Fic(Base):
    __tablename__ = "fics"

    id: Mapped[int] = mapped_column(primary_key=True)
    # None para fics cargados a mano (origen="manual"): no tienen una obra
    # real en AO3 de la que sacar este id, así que el importador/sync los
    # tiene que saltar en vez de intentar pedirle la página a AO3.
    ao3_id: Mapped[str | None] = mapped_column(String(50), unique=True, index=True, nullable=True)
    # 'ao3' (default, llegó por el importador) | 'manual' (lo cargaste vos)
    origen: Mapped[str] = mapped_column(String(10), default="ao3", server_default="ao3", index=True)

    titulo: Mapped[str] = mapped_column(String(500))
    autor: Mapped[str] = mapped_column(String(255))
    autor_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    url: Mapped[str] = mapped_column(String(1000))

    word_count: Mapped[int] = mapped_column(Integer, default=0, index=True)
    chapters_published: Mapped[int] = mapped_column(Integer, default=1)
    # None = AO3 muestra "?" (fic sin plan de capítulos totales fijado)
    chapters_total: Mapped[int | None] = mapped_column(Integer, nullable=True)
    complete: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    restricted: Mapped[bool] = mapped_column(Boolean, default=False)

    # Vocabulario fijo y pequeño de AO3, sin necesidad de tabla propia:
    # rating: General Audiences | Teen And Up | Mature | Explicit | Not Rated
    rating: Mapped[str | None] = mapped_column(String(30), nullable=True)
    # categorias/warnings son multivaluados pero de vocabulario cerrado y no se
    # agregan en stats.py; se guardan como texto separado por "|" en vez de
    # tablas de unión, a diferencia de fandoms/ships/personajes/tags.
    categorias: Mapped[str | None] = mapped_column(String(255), nullable=True)
    warnings: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # "Language:" de AO3, ej. "English", "Español". Single-valued.
    idioma: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)

    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Nota privada del bookmark ("Bookmarker's Notes" en AO3, si escribió
    # una) — se pisa con lo último visto en la página de bookmarks, así que
    # si la borra en AO3 también desaparece de acá.
    nota_bookmark: Mapped[str | None] = mapped_column(Text, nullable=True)

    fecha_publicacion: Mapped[datetime.date | None] = mapped_column(
        Date, nullable=True, index=True
    )
    fecha_actualizacion: Mapped[datetime.date | None] = mapped_column(
        Date, nullable=True, index=True
    )
    fecha_primer_import: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=_utcnow, index=True
    )
    # Última vez que el importador confirmó el estado del fic contra AO3.
    # Sostiene la caché "no volver a pedir salvo que pasen N días" (Tarea 2).
    ultima_revision: Mapped[datetime.datetime | None] = mapped_column(
        DateTime, nullable=True, index=True
    )
    deleted_detected_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime, nullable=True, index=True
    )

    fandoms: Mapped[list[Fandom]] = relationship(
        secondary="fic_fandoms", back_populates="fics"
    )
    ships: Mapped[list[Ship]] = relationship(
        secondary="fic_ships", back_populates="fics"
    )
    personajes: Mapped[list[Personaje]] = relationship(
        secondary="fic_personajes", back_populates="fics"
    )
    tags_adicionales: Mapped[list[TagAdicional]] = relationship(
        secondary="fic_tags_adicionales", back_populates="fics"
    )
    etiquetas_personales: Mapped[list[EtiquetaPersonal]] = relationship(
        secondary="fic_etiquetas_personales", back_populates="fics"
    )
    colecciones: Mapped[list["Coleccion"]] = relationship(
        secondary="coleccion_fics", back_populates="fics"
    )

    lecturas: Mapped[list["Lectura"]] = relationship(
        back_populates="fic", cascade="all, delete-orphan"
    )
    resenas: Mapped[list["Resena"]] = relationship(
        back_populates="fic", cascade="all, delete-orphan"
    )
    archivos: Mapped[list["Archivo"]] = relationship(
        back_populates="fic", cascade="all, delete-orphan"
    )

    @property
    def tiene_copia_html(self) -> bool:
        """Para ListaFicOut: si una lista de recomendaciones puede ofrecer
        la copia archivada de este fic además del link a AO3."""
        return any(a.formato == "html" for a in self.archivos)


class Lectura(Base):
    __tablename__ = "lecturas"

    id: Mapped[int] = mapped_column(primary_key=True)
    fic_id: Mapped[int] = mapped_column(
        ForeignKey("fics.id", ondelete="CASCADE"), index=True
    )

    fecha_inicio: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    fecha_fin: Mapped[datetime.date | None] = mapped_column(
        Date, nullable=True, index=True
    )
    # 'leyendo' | 'leido' | 'abandonado' | 'pendiente'
    estado: Mapped[str] = mapped_column(String(20), index=True)
    es_relectura: Mapped[bool] = mapped_column(Boolean, default=False)

    fic: Mapped[Fic] = relationship(back_populates="lecturas")


class DiaLectura(Base):
    """Un check-in manual de 'hoy leí' (botón en Perfil), para que la racha
    cuente los días en que estás metida en un fic largo que todavía no
    terminaste — `racha_dias_lectura` hoy solo mira `Lectura.fecha_fin`, que
    no existe hasta que marcás el fic como 'leído'. No depende de ningún fic
    en particular: es solo "este día conté como día de lectura"."""

    __tablename__ = "dias_lectura"

    id: Mapped[int] = mapped_column(primary_key=True)
    fecha: Mapped[datetime.date] = mapped_column(Date, unique=True, index=True)
    creado_en: Mapped[datetime.datetime] = mapped_column(DateTime, default=_utcnow)


class Resena(Base):
    __tablename__ = "resenas"

    id: Mapped[int] = mapped_column(primary_key=True)
    fic_id: Mapped[int] = mapped_column(
        ForeignKey("fics.id", ondelete="CASCADE"), index=True
    )

    # 1.0 a 5.0 en pasos de 0.5 (validado en la capa de aplicación, no en DB)
    rating: Mapped[float] = mapped_column(Float)
    texto: Mapped[str | None] = mapped_column(Text, nullable=True)
    contiene_spoilers: Mapped[bool] = mapped_column(Boolean, default=False)
    hizo_llorar: Mapped[bool] = mapped_column(Boolean, default=False)
    fecha: Mapped[datetime.date] = mapped_column(
        Date, default=datetime.date.today, index=True
    )

    fic: Mapped[Fic] = relationship(back_populates="resenas")
    imagenes: Mapped[list["ResenaImagen"]] = relationship(
        back_populates="resena", cascade="all, delete-orphan", order_by="ResenaImagen.orden"
    )


class ResenaImagen(Base):
    __tablename__ = "resena_imagenes"

    id: Mapped[int] = mapped_column(primary_key=True)
    resena_id: Mapped[int] = mapped_column(
        ForeignKey("resenas.id", ondelete="CASCADE"), index=True
    )
    ruta_archivo: Mapped[str] = mapped_column(String(500))
    orden: Mapped[int] = mapped_column(Integer, default=0)
    creado_en: Mapped[datetime.datetime] = mapped_column(DateTime, default=_utcnow)

    resena: Mapped[Resena] = relationship(back_populates="imagenes")


class Coleccion(Base):
    __tablename__ = "colecciones"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(255))
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    orden: Mapped[int] = mapped_column(Integer, default=0)
    # 'personalizada' (default) | 'fandom' | 'ship' | 'estado'
    # El mockup agrupa colecciones automáticas por fandom/ship/estado de
    # lectura además de las manuales; se guarda el tipo para poder
    # distinguirlas y recalcular las automáticas sin tocar las manuales.
    tipo: Mapped[str] = mapped_column(String(20), default="personalizada")

    fics: Mapped[list[Fic]] = relationship(secondary="coleccion_fics", back_populates="colecciones")


class ColeccionFic(Base):
    __tablename__ = "coleccion_fics"

    coleccion_id: Mapped[int] = mapped_column(
        ForeignKey("colecciones.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    fic_id: Mapped[int] = mapped_column(
        ForeignKey("fics.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class ListaRecomendada(Base):
    """Una lista de fics armada para compartir por link público (ver
    app/api/routers/recomendaciones.py) — a diferencia de Coleccion, no es
    para organizar tu propia biblioteca sino para mandarle a alguien de
    afuera una selección con resumen/tags/link a AO3 de cada uno."""

    __tablename__ = "listas_recomendadas"

    id: Mapped[int] = mapped_column(primary_key=True)
    token: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    titulo: Mapped[str | None] = mapped_column(String(200), nullable=True)
    nota: Mapped[str | None] = mapped_column(Text, nullable=True)
    creado_en: Mapped[datetime.datetime] = mapped_column(DateTime, default=_utcnow)

    # viewonly: el orden se escribe a mano en ListaRecomendadaFic.orden al
    # crear la lista (ver el router), un `secondary` simple no sabe de esa
    # columna extra.
    fics: Mapped[list["Fic"]] = relationship(
        secondary="lista_recomendada_fics",
        order_by="ListaRecomendadaFic.orden",
        viewonly=True,
    )


class ListaRecomendadaFic(Base):
    __tablename__ = "lista_recomendada_fics"

    lista_id: Mapped[int] = mapped_column(
        ForeignKey("listas_recomendadas.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    fic_id: Mapped[int] = mapped_column(
        ForeignKey("fics.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    orden: Mapped[int] = mapped_column(Integer, default=0)


class Archivo(Base):
    __tablename__ = "archivos"

    id: Mapped[int] = mapped_column(primary_key=True)
    fic_id: Mapped[int] = mapped_column(
        ForeignKey("fics.id", ondelete="CASCADE"), index=True
    )

    formato: Mapped[str] = mapped_column(String(20))
    ruta_local: Mapped[str] = mapped_column(String(1000))
    hash_sha256: Mapped[str] = mapped_column(String(64), index=True)
    tamano: Mapped[int] = mapped_column(Integer)
    fecha_descarga: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=_utcnow, index=True
    )

    fic: Mapped[Fic] = relationship(back_populates="archivos")

    __table_args__ = (UniqueConstraint("fic_id", "formato", name="uq_archivo_fic_formato"),)


class Novedad(Base):
    """Cambio detectado en un fic ya conocido al volver a revisarlo contra
    AO3: capítulo nuevo o pasó a completo. Se genera comparando contra lo
    que había antes de pisar los datos en upsert_fic (ver importer.py) — no
    aplica a un fic recién importado por primera vez, ahí no hay "antes"."""

    __tablename__ = "novedades"

    id: Mapped[int] = mapped_column(primary_key=True)
    fic_id: Mapped[int] = mapped_column(
        ForeignKey("fics.id", ondelete="CASCADE"), index=True
    )
    # 'capitulo_nuevo' | 'completado'
    tipo: Mapped[str] = mapped_column(String(30), index=True)
    # Capítulos publicados al momento de detectar el cambio, para el mensaje
    # ("ahora tiene 5 capítulos") sin tener que ir a buscar el estado actual
    # del fic (que para entonces puede haber cambiado de nuevo).
    capitulos_publicados: Mapped[int] = mapped_column(Integer)
    detectado_en: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=_utcnow, index=True
    )
    leida: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    fic: Mapped[Fic] = relationship()


class ImportLog(Base):
    __tablename__ = "import_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    fecha: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=_utcnow, index=True
    )
    # 'bookmarks' | 'history' | 'fic' | 'check-deleted' | 'download'
    tipo: Mapped[str] = mapped_column(String(30), index=True)
    fics_nuevos: Mapped[int] = mapped_column(Integer, default=0)
    fics_actualizados: Mapped[int] = mapped_column(Integer, default=0)
    errores: Mapped[int] = mapped_column(Integer, default=0)
    # Detalle textual de errores (uno por línea). No pedido explícitamente,
    # pero sin esto no hay forma de diagnosticar un import de horas que
    # terminó con errores > 0.
    errores_detalle: Mapped[str | None] = mapped_column(Text, nullable=True)


class PerfilConfig(Base):
    """Fila única (id=1) con la personalización del perfil: avatar y portada.

    No hay usuarios/cuentas (ver Tarea 1) — esto es "cómo se ve mi copia de
    la app", no un perfil social. Los archivos en sí viven en
    data/perfil/, esta tabla solo guarda las rutas.
    """

    __tablename__ = "perfil_config"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre_usuario: Mapped[str | None] = mapped_column(String(100), nullable=True)
    handle: Mapped[str | None] = mapped_column(String(50), nullable=True)
    pronombres: Mapped[str | None] = mapped_column(String(50), nullable=True)
    # Etiqueta corta y libre debajo del nombre (ej. "Protagonist", "she who
    # reads at 3am") — texto propio, no un preset fijo.
    insignia: Mapped[str | None] = mapped_column(String(50), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    avatar_ruta: Mapped[str | None] = mapped_column(String(500), nullable=True)
    portada_ruta: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # Posición del recorte dentro del marco circular/rectangular, como CSS
    # `background-position` ("50% 50%" = centrado, default). Se ajusta
    # arrastrando la imagen en el modo "mover" del menú de la foto.
    avatar_posicion: Mapped[str] = mapped_column(String(20), nullable=False, default="50% 50%")
    portada_posicion: Mapped[str] = mapped_column(String(20), nullable=False, default="50% 50%")
    cita_texto: Mapped[str | None] = mapped_column(Text, nullable=True)
    cita_fuente: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Ids de Fic elegidos a mano para el grid visible de Favoritos (los otros
    # miembros de la colección "Favoritos" quedan igual, solo no se muestran
    # ahí). CSV en orden, ej. "12,45,3,89". None = todavía no eligió ninguno,
    # se sigue mostrando el fallback alfabético de siempre.
    favoritos_destacados: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Qué ilustración mostrar en el arco de cada tarjeta de Favoritos, por
    # fic_id. JSON, ej. {"12": {"tipo": "ninguna"}, "45": {"tipo": "custom",
    # "ext": ".png"}} — un fic que no aparece acá usa el default ("flor").
    favoritos_ilustraciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Gifs chiquitos y opcionales para decorar el perfil — se suben desde
    # Ajustes, nunca desde la pantalla de Perfil (que solo los muestra si ya
    # están puestos, sin invitar a completar los que faltan).
    gif1_ruta: Mapped[str | None] = mapped_column(String(500), nullable=True)
    gif2_ruta: Mapped[str | None] = mapped_column(String(500), nullable=True)
    gif3_ruta: Mapped[str | None] = mapped_column(String(500), nullable=True)


class EmojiPersonalizado(Base):
    """Sticker subido a mano, referenciable como :nombre: en cualquier texto
    que pase por <ConEmoji> (ver frontend/src/components/ConEmoji.jsx) — a
    diferencia de un emoji de Unicode normal, esto es una imagen elegida
    por la usuaria, sin depender de que exista en el estándar de Unicode."""

    __tablename__ = "emojis_personalizados"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    ruta_archivo: Mapped[str] = mapped_column(String(500))
    creado_en: Mapped[datetime.datetime] = mapped_column(DateTime, default=_utcnow)
