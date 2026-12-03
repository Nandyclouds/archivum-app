"""Queries de estadísticas sobre la biblioteca.

Todas las funciones reciben una Session de SQLAlchemy ya abierta y devuelven
listas de tuplas simples o dicts, listas para servir desde la API o imprimir
en el CLI. No hay estado ni side effects.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.models import (
    Coleccion,
    DiaLectura,
    Fandom,
    Fic,
    FicFandom,
    FicShip,
    FicTagAdicional,
    Lectura,
    Resena,
    Ship,
    TagAdicional,
)


@dataclass
class PeriodoPalabras:
    periodo: str  # "2026-01" o "2026"
    palabras: int
    fics: int


def palabras_leidas_por_mes(session: Session, anio: int | None = None) -> list[PeriodoPalabras]:
    """Palabras leídas agrupadas por mes (fecha_fin de lecturas con estado 'leido')."""
    periodo = func.strftime("%Y-%m", Lectura.fecha_fin)
    query = (
        session.query(
            periodo.label("periodo"),
            func.coalesce(func.sum(Fic.word_count), 0).label("palabras"),
            func.count(Lectura.id).label("fics"),
        )
        .join(Fic, Fic.id == Lectura.fic_id)
        .filter(Lectura.estado == "leido", Lectura.fecha_fin.isnot(None))
    )
    if anio is not None:
        query = query.filter(func.strftime("%Y", Lectura.fecha_fin) == str(anio))
    query = query.group_by(periodo).order_by(periodo)
    return [PeriodoPalabras(*row) for row in query.all()]


def palabras_leidas_por_anio(session: Session) -> list[PeriodoPalabras]:
    periodo = func.strftime("%Y", Lectura.fecha_fin)
    query = (
        session.query(
            periodo.label("periodo"),
            func.coalesce(func.sum(Fic.word_count), 0).label("palabras"),
            func.count(Lectura.id).label("fics"),
        )
        .join(Fic, Fic.id == Lectura.fic_id)
        .filter(Lectura.estado == "leido", Lectura.fecha_fin.isnot(None))
        .group_by(periodo)
        .order_by(periodo)
    )
    return [PeriodoPalabras(*row) for row in query.all()]


def _filtrar_por_anio_leido(query, join_col, anio: int):
    """Restringe una query de fandoms/ships a fics leídos en un año dado.

    `anio` filtra por `Lectura.fecha_fin` (cuándo se terminó de leer), no por
    fecha de publicación del fic — "top fandoms de 2024" significa "lo que
    más leíste en 2024", pudiendo incluir fics publicados en cualquier año.
    """
    return query.join(Lectura, Lectura.fic_id == join_col).filter(
        Lectura.estado == "leido",
        Lectura.fecha_fin.isnot(None),
        func.strftime("%Y", Lectura.fecha_fin) == str(anio),
    )


def top_fandoms(session: Session, limite: int = 10, anio: int | None = None) -> list[tuple[str, int]]:
    """Fandoms con más fics en la biblioteca, de más a menos.

    Con `anio`, restringe a fics cuya lectura se completó ese año (ver
    `_filtrar_por_anio_leido`).
    """
    query = (
        session.query(Fandom.nombre, func.count(func.distinct(FicFandom.fic_id)).label("total"))
        .join(FicFandom, FicFandom.fandom_id == Fandom.id)
    )
    if anio is not None:
        query = _filtrar_por_anio_leido(query, FicFandom.fic_id, anio)
    query = (
        query.group_by(Fandom.nombre)
        .order_by(func.count(func.distinct(FicFandom.fic_id)).desc())
        .limit(limite)
    )
    return list(query.all())


def top_ships(
    session: Session, limite: int = 10, tipo: str | None = None, anio: int | None = None
) -> list[tuple[str, int]]:
    """Ships con más fics en la biblioteca, de más a menos.

    AO3 distingue "/" (pairing romántico) de "&" (relación platónica/familiar)
    en el nombre del tag, y eso ya se guarda en `Ship.tipo` al importar (ver
    `parser.infer_ship_tipo`). Sin filtrar por tipo acá, "ships favoritos"
    termina mezclando parejas románticas con vínculos de amistad/familia.
    Pasar tipo='romantico' o tipo='platonico' para separarlos. Con `anio`,
    restringe a fics leídos ese año (ver `_filtrar_por_anio_leido`).
    """
    query = (
        session.query(Ship.nombre, func.count(func.distinct(FicShip.fic_id)).label("total"))
        .join(FicShip, FicShip.ship_id == Ship.id)
    )
    if tipo is not None:
        query = query.filter(Ship.tipo == tipo)
    if anio is not None:
        query = _filtrar_por_anio_leido(query, FicShip.fic_id, anio)
    query = (
        query.group_by(Ship.nombre)
        .order_by(func.count(func.distinct(FicShip.fic_id)).desc())
        .limit(limite)
    )
    return list(query.all())


# Límites superiores (exclusivos) de cada bucket, en palabras.
BUCKETS_LONGITUD = [
    ("drabble (<1k)", 1_000),
    ("corto (1k-10k)", 10_000),
    ("mediano (10k-40k)", 40_000),
    ("largo (40k-100k)", 100_000),
    ("epico (100k+)", None),
]


def distribucion_longitud(session: Session) -> list[tuple[str, int]]:
    """Cantidad de fics LEÍDOS por rango de word_count (no toda la
    biblioteca: un fic pendiente no aporta a "cuánto leíste" de cada
    tamaño). .distinct() por si hubo relecturas del mismo fic."""
    whens = []
    limite_anterior = 0
    for etiqueta, limite in BUCKETS_LONGITUD:
        if limite is None:
            whens.append((Fic.word_count >= limite_anterior, etiqueta))
        else:
            whens.append(
                ((Fic.word_count >= limite_anterior) & (Fic.word_count < limite), etiqueta)
            )
        limite_anterior = limite or limite_anterior

    bucket = case(*whens, else_="sin_clasificar")
    query = (
        session.query(bucket.label("bucket"), func.count(func.distinct(Fic.id)))
        .join(Lectura, Lectura.fic_id == Fic.id)
        .filter(Lectura.estado == "leido")
        .group_by(bucket)
    )
    orden = {etiqueta: i for i, (etiqueta, _) in enumerate(BUCKETS_LONGITUD)}
    resultados = list(query.all())
    resultados.sort(key=lambda r: orden.get(r[0], len(orden)))
    return resultados


def ratio_wip_vs_completos(session: Session) -> dict[str, int]:
    query = session.query(Fic.complete, func.count(Fic.id)).group_by(Fic.complete)
    conteo = {"completos": 0, "wip": 0}
    for complete, total in query.all():
        conteo["completos" if complete else "wip"] = total
    return conteo


def total_relecturas(session: Session, anio: int | None = None) -> int:
    query = session.query(func.count(Lectura.id)).filter(Lectura.es_relectura.is_(True))
    if anio is not None:
        query = query.filter(
            Lectura.fecha_fin.isnot(None), func.strftime("%Y", Lectura.fecha_fin) == str(anio)
        )
    return query.scalar()


def relecturas_por_fic(session: Session, limite: int = 10, anio: int | None = None) -> list[tuple[str, int]]:
    """Fics más releídos, de más a menos."""
    query = (
        session.query(Fic.titulo, func.count(Lectura.id).label("relecturas"))
        .join(Lectura, Lectura.fic_id == Fic.id)
        .filter(Lectura.es_relectura.is_(True))
    )
    if anio is not None:
        query = query.filter(
            Lectura.fecha_fin.isnot(None), func.strftime("%Y", Lectura.fecha_fin) == str(anio)
        )
    query = query.group_by(Fic.id).order_by(func.count(Lectura.id).desc()).limit(limite)
    return list(query.all())


def promedio_rating_por_fandom(session: Session, minimo_resenas: int = 1) -> list[tuple[str, float, int]]:
    """Promedio de rating personal por fandom, con cantidad de reseñas consideradas."""
    query = (
        session.query(
            Fandom.nombre,
            func.avg(Resena.rating).label("promedio"),
            func.count(Resena.id).label("total_resenas"),
        )
        .join(FicFandom, FicFandom.fandom_id == Fandom.id)
        .join(Resena, Resena.fic_id == FicFandom.fic_id)
        .group_by(Fandom.nombre)
        .having(func.count(Resena.id) >= minimo_resenas)
        .order_by(func.avg(Resena.rating).desc())
    )
    return list(query.all())


def conteo_por_estado_lectura(session: Session) -> dict[str, int]:
    """Cantidad de fics distintos según el estado de su lectura más reciente
    (si un fic tiene varias lecturas -relecturas-, solo cuenta la última)."""
    ultimas = (
        session.query(Lectura.fic_id, func.max(Lectura.id).label("ultima_id"))
        .group_by(Lectura.fic_id)
        .subquery()
    )
    query = (
        session.query(Lectura.estado, func.count(Lectura.id))
        .join(ultimas, Lectura.id == ultimas.c.ultima_id)
        .group_by(Lectura.estado)
    )
    return dict(query.all())


def racha_dias_lectura(session: Session) -> int:
    """Días consecutivos con al menos un día "contado" como lectura,
    terminando en el día más reciente registrado (no necesariamente hoy).

    Un día cuenta por dos caminos, que se combinan:
    - Terminaste un fic ese día (`Lectura.fecha_fin` con estado 'leido').
    - Lo marcaste a mano con el botón "Leí hoy" (tabla `dias_lectura`) —
      para los días metida en un fic largo que todavía no terminaste, que
      si no quedarían afuera de la racha hasta el día que lo termines.

    OJO: `fecha_fin` muchas veces es una aproximación, no la fecha exacta en
    que se terminó de leer (ver `importer.apply_bookmark_tags`: cuando un tag
    "Leídos <año>" no coincide con el año del bookmark real, se aproxima al
    1 de julio de ese año). Esta racha es tan precisa como esas fechas (y,
    para los días marcados a mano, como precisa seas marcando el botón).
    """
    fechas_terminadas = (
        session.query(Lectura.fecha_fin)
        .filter(Lectura.estado == "leido", Lectura.fecha_fin.isnot(None))
        .distinct()
        .all()
    )
    fechas_marcadas = session.query(DiaLectura.fecha).distinct().all()
    dias = sorted({f[0] for f in fechas_terminadas} | {f[0] for f in fechas_marcadas}, reverse=True)
    if not dias:
        return 0
    racha = 1
    for anterior, siguiente in zip(dias, dias[1:]):
        if (anterior - siguiente).days == 1:
            racha += 1
        else:
            break
    return racha


def calendario_racha(session: Session, dias: int = 35) -> list[dict]:
    """Los últimos `dias` días (terminando hoy), con un nivel de 0 a 3 según
    cuánta actividad hubo ese día — mismas dos fuentes que `racha_dias_lectura`
    (fics terminados + "Leí hoy" marcado a mano), para el mini-calendario tipo
    heatmap de Perfil. Se devuelve del más viejo al más nuevo."""
    hoy = datetime.date.today()
    desde = hoy - datetime.timedelta(days=dias - 1)
    conteo_terminadas = dict(
        session.query(Lectura.fecha_fin, func.count(Lectura.id))
        .filter(Lectura.estado == "leido", Lectura.fecha_fin.isnot(None), Lectura.fecha_fin >= desde)
        .group_by(Lectura.fecha_fin)
        .all()
    )
    marcadas = {
        f[0] for f in session.query(DiaLectura.fecha).filter(DiaLectura.fecha >= desde).distinct().all()
    }

    resultado = []
    for i in range(dias):
        fecha = desde + datetime.timedelta(days=i)
        cantidad = conteo_terminadas.get(fecha, 0)
        if cantidad == 0 and fecha in marcadas:
            cantidad = 1
        nivel = 0 if cantidad == 0 else min(cantidad, 3)
        resultado.append({"fecha": fecha.isoformat(), "nivel": nivel})
    return resultado


def resumen_general(session: Session, anio: int | None = None) -> dict:
    """Bloque de números para el panel principal: palabras, fics, fandoms, ships.

    `total_lecturas_leido` y `total_palabras_leidas` cuentan cada lectura
    (incluidas relecturas) por separado: si releíste un fic de 1000 palabras,
    suma 2 lecturas y 2000 palabras, no 1. `total_fics` es el tamaño de la
    biblioteca completa (incluye pendientes/sin marcar), no "leídos" — no se
    filtra por año (no tiene fecha de lectura asociada).

    Con `anio`, todo lo demás se restringe a lecturas completadas ese año
    (mismo criterio que `top_fandoms`/`top_ships`, ver `_filtrar_por_anio_leido`).

    `total_lecturas_leyendo`/`total_palabras_leyendo` son aparte: fics que
    está leyendo AHORA (estado='leyendo', sin fecha_fin todavía), así que no
    tiene sentido filtrarlos por año — son siempre el total actual, se pida
    el año que se pida. Van separados de los "leídos" a propósito: contarlos
    juntos haría que "palabras leídas" incluyera fics que todavía no terminó.
    """
    total_fics = session.query(func.count(Fic.id)).scalar()

    lecturas_leido = session.query(func.count(Lectura.id)).filter(Lectura.estado == "leido")
    palabras_leidas = (
        session.query(func.coalesce(func.sum(Fic.word_count), 0))
        .join(Lectura, Lectura.fic_id == Fic.id)
        .filter(Lectura.estado == "leido")
    )
    fandoms_leidos = session.query(func.count(func.distinct(FicFandom.fandom_id)))
    ships_leidos = session.query(func.count(func.distinct(FicShip.ship_id)))
    if anio is not None:
        lecturas_leido = lecturas_leido.filter(func.strftime("%Y", Lectura.fecha_fin) == str(anio))
        palabras_leidas = palabras_leidas.filter(func.strftime("%Y", Lectura.fecha_fin) == str(anio))
        fandoms_leidos = _filtrar_por_anio_leido(fandoms_leidos, FicFandom.fic_id, anio)
        ships_leidos = _filtrar_por_anio_leido(ships_leidos, FicShip.fic_id, anio)

    lecturas_leyendo = session.query(func.count(Lectura.id)).filter(Lectura.estado == "leyendo")
    palabras_leyendo = (
        session.query(func.coalesce(func.sum(Fic.word_count), 0))
        .join(Lectura, Lectura.fic_id == Fic.id)
        .filter(Lectura.estado == "leyendo")
    )

    return {
        "total_fics": total_fics,
        "total_lecturas_leido": lecturas_leido.scalar(),
        "total_palabras_leidas": palabras_leidas.scalar(),
        "total_lecturas_leyendo": lecturas_leyendo.scalar(),
        "total_palabras_leyendo": palabras_leyendo.scalar(),
        "total_fandoms": fandoms_leidos.scalar(),
        "total_ships": ships_leidos.scalar(),
    }


def fic_mas_largo_leido(session: Session, anio: int | None = None) -> Fic | None:
    """El fic leído (estado='leido') con más palabras, opcionalmente filtrado por año."""
    query = session.query(Fic).join(Lectura, Lectura.fic_id == Fic.id).filter(Lectura.estado == "leido")
    if anio is not None:
        query = query.filter(func.strftime("%Y", Lectura.fecha_fin) == str(anio))
    return query.order_by(Fic.word_count.desc()).first()


# --- Wrapped: a diferencia de top_fandoms/top_ships de arriba (que sin
# `anio` cuentan TODA la biblioteca, leída o no — tiene sentido para
# "sugerencias de filtro" en Buscar), acá siempre se trata de "lo que LEÍSTE",
# con o sin año puesto: por eso filtran por Lectura.estado='leido' siempre,
# y por año solo si se pide. De ahí el "_leidos" en el nombre.


def _filtrar_leido(query, join_col, anio: int | None):
    query = query.join(Lectura, Lectura.fic_id == join_col).filter(
        Lectura.estado == "leido", Lectura.fecha_fin.isnot(None)
    )
    if anio is not None:
        query = query.filter(func.strftime("%Y", Lectura.fecha_fin) == str(anio))
    return query


def top_fandoms_leidos(session: Session, limite: int = 10, anio: int | None = None) -> list[tuple[str, int]]:
    query = session.query(Fandom.nombre, func.count(func.distinct(FicFandom.fic_id)).label("total")).join(
        FicFandom, FicFandom.fandom_id == Fandom.id
    )
    query = _filtrar_leido(query, FicFandom.fic_id, anio)
    query = (
        query.group_by(Fandom.nombre).order_by(func.count(func.distinct(FicFandom.fic_id)).desc()).limit(limite)
    )
    return list(query.all())


def top_ships_leidos(
    session: Session, limite: int = 10, tipo: str | None = None, anio: int | None = None
) -> list[tuple[str, int]]:
    query = session.query(Ship.nombre, func.count(func.distinct(FicShip.fic_id)).label("total")).join(
        FicShip, FicShip.ship_id == Ship.id
    )
    if tipo is not None:
        query = query.filter(Ship.tipo == tipo)
    query = _filtrar_leido(query, FicShip.fic_id, anio)
    query = query.group_by(Ship.nombre).order_by(func.count(func.distinct(FicShip.fic_id)).desc()).limit(limite)
    return list(query.all())


def top_tags_leidos(session: Session, limite: int = 10, anio: int | None = None) -> list[tuple[str, int]]:
    query = session.query(
        TagAdicional.nombre, func.count(func.distinct(FicTagAdicional.fic_id)).label("total")
    ).join(FicTagAdicional, FicTagAdicional.tag_id == TagAdicional.id)
    query = _filtrar_leido(query, FicTagAdicional.fic_id, anio)
    query = (
        query.group_by(TagAdicional.nombre)
        .order_by(func.count(func.distinct(FicTagAdicional.fic_id)).desc())
        .limit(limite)
    )
    return list(query.all())


def top_autores_leidos(session: Session, limite: int = 10, anio: int | None = None) -> list[tuple[str, int]]:
    query = session.query(Fic.autor, func.count(func.distinct(Fic.id)).label("total"))
    query = _filtrar_leido(query, Fic.id, anio)
    query = query.group_by(Fic.autor).order_by(func.count(func.distinct(Fic.id)).desc()).limit(limite)
    return list(query.all())


def total_veces_hizo_llorar(session: Session, anio: int | None = None) -> int:
    query = session.query(func.count(Resena.id)).join(Fic, Fic.id == Resena.fic_id).filter(
        Resena.hizo_llorar.is_(True)
    )
    if anio is not None:
        query = _filtrar_leido(query, Fic.id, anio)
    return query.scalar()


def resena_al_azar(session: Session, anio: int | None = None) -> Resena | None:
    """Una reseña con texto, elegida al azar (para la tarjeta "sorpresa" del
    Wrapped). Con `anio`, restringida a fics leídos ese año."""
    query = (
        session.query(Resena)
        .join(Fic, Fic.id == Resena.fic_id)
        .filter(Resena.texto.isnot(None), Resena.texto != "")
    )
    if anio is not None:
        query = _filtrar_leido(query, Fic.id, anio)
    return query.order_by(func.random()).first()


def anios_con_lecturas(session: Session) -> list[int]:
    """Años (como int) en los que se terminó de leer al menos un fic, de más
    reciente a más antiguo — para el selector de año del Wrapped."""
    periodo = func.strftime("%Y", Lectura.fecha_fin)
    query = (
        session.query(periodo)
        .filter(Lectura.estado == "leido", Lectura.fecha_fin.isnot(None))
        .distinct()
        .order_by(periodo.desc())
    )
    return [int(row[0]) for row in query.all()]


# Total aproximado de palabras de la trilogía de "El Señor de los Anillos"
# (las tres novelas), para la comparación divertida de la tarjeta de palabras.
PALABRAS_SENOR_DE_LOS_ANILLOS = 481_103
# Velocidad de lectura silenciosa promedio, para estimar horas leídas.
PALABRAS_POR_MINUTO = 200


def wrapped(session: Session, anio: int | None = None) -> dict:
    """Arma de una sola vez todos los datos para la pantalla de Wrapped (ver
    screens/Wrapped.jsx): con `anio`, es el resumen de ese año; sin él, es el
    de toda la historia de la biblioteca. Todo acá es de fics LEÍDOS
    (ver `_filtrar_leido`) — a diferencia de `top_fandoms`/`top_ships`, que
    sin año cuentan la biblioteca entera incluyendo lo no leído."""
    resumen = resumen_general(session, anio=anio)
    palabras = resumen["total_palabras_leidas"]
    fic_largo = fic_mas_largo_leido(session, anio=anio)
    autor = top_autores_leidos(session, limite=1, anio=anio)
    releido = relecturas_por_fic(session, limite=1, anio=anio)
    resena = resena_al_azar(session, anio=anio)

    return {
        "anio": anio,
        "anios_disponibles": anios_con_lecturas(session),
        "total_fics_leidos": resumen["total_lecturas_leido"],
        "total_palabras_leidas": palabras,
        "total_fandoms": resumen["total_fandoms"],
        "total_ships": resumen["total_ships"],
        "total_relecturas": total_relecturas(session, anio=anio),
        "total_veces_lloro": total_veces_hizo_llorar(session, anio=anio),
        "racha_actual": racha_dias_lectura(session),
        "horas_leyendo_aprox": round(palabras / PALABRAS_POR_MINUTO / 60, 1) if palabras else 0,
        "veces_senor_de_los_anillos": round(palabras / PALABRAS_SENOR_DE_LOS_ANILLOS, 2) if palabras else 0,
        "top_fandoms": [{"nombre": n, "total": t} for n, t in top_fandoms_leidos(session, 5, anio)],
        "top_ships_romanticos": [
            {"nombre": n, "total": t} for n, t in top_ships_leidos(session, 5, "romantico", anio)
        ],
        "top_ships_amistad": [
            {"nombre": n, "total": t} for n, t in top_ships_leidos(session, 5, "platonico", anio)
        ],
        "top_tags": [{"nombre": n, "total": t} for n, t in top_tags_leidos(session, 8, anio)],
        "autor_favorito": {"nombre": autor[0][0], "total": autor[0][1]} if autor else None,
        "fic_mas_largo": (
            {
                "id": fic_largo.id,
                "titulo": fic_largo.titulo,
                "autor": fic_largo.autor,
                "word_count": fic_largo.word_count,
            }
            if fic_largo
            else None
        ),
        "fic_mas_releido": (
            {"titulo": releido[0][0], "relecturas": releido[0][1]} if releido else None
        ),
        "resena_al_azar": (
            {
                "fic_id": resena.fic_id,
                "titulo": resena.fic.titulo,
                "autor": resena.fic.autor,
                "rating": resena.rating,
                "texto": resena.texto,
            }
            if resena
            else None
        ),
    }
