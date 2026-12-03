from __future__ import annotations

import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import stats as stats_module
from app.database import get_session
from app.models import DiaLectura
from app.schemas import DiaLecturaCreate, DiaLecturaOut
from app.stats import PeriodoPalabras

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/resumen")
def resumen(anio: int | None = None, db: Session = Depends(get_session)):
    datos = stats_module.resumen_general(db, anio=anio)
    datos["racha_dias"] = stats_module.racha_dias_lectura(db)
    hoy = datetime.date.today()
    datos["racha_hoy_marcada"] = (
        db.query(DiaLectura).filter(DiaLectura.fecha == hoy).one_or_none() is not None
    )
    return datos


@router.get("/calendario-racha")
def calendario_racha(dias: int = 35, db: Session = Depends(get_session)):
    return stats_module.calendario_racha(db, dias=dias)


@router.post("/dias-lectura", response_model=DiaLecturaOut, status_code=201)
def marcar_dia_lectura(payload: DiaLecturaCreate, db: Session = Depends(get_session)):
    """Botón 'Leí hoy' en Perfil — marca un día como día de lectura aunque
    no hayas terminado ningún fic, para que cuente en la racha. Idempotente:
    marcar dos veces el mismo día no rompe nada."""
    fecha = payload.fecha or datetime.date.today()
    dia = db.query(DiaLectura).filter(DiaLectura.fecha == fecha).one_or_none()
    if dia is None:
        dia = DiaLectura(fecha=fecha)
        db.add(dia)
        db.commit()
        db.refresh(dia)
    return dia


@router.delete("/dias-lectura/{fecha}", status_code=204)
def desmarcar_dia_lectura(fecha: datetime.date, db: Session = Depends(get_session)):
    """Deshace un check-in de 'Leí hoy' marcado por error."""
    dia = db.query(DiaLectura).filter(DiaLectura.fecha == fecha).one_or_none()
    if dia is None:
        raise HTTPException(status_code=404, detail="Ese día no estaba marcado.")
    db.delete(dia)
    db.commit()


@router.get("/fic-mas-largo")
def fic_mas_largo(anio: int | None = None, db: Session = Depends(get_session)):
    fic = stats_module.fic_mas_largo_leido(db, anio=anio)
    if fic is None:
        return None
    return {"id": fic.id, "titulo": fic.titulo, "word_count": fic.word_count}


@router.get("/top-fandoms")
def top_fandoms(limite: int = 10, anio: int | None = None, db: Session = Depends(get_session)):
    return [{"nombre": n, "total": t} for n, t in stats_module.top_fandoms(db, limite, anio=anio)]


@router.get("/top-ships")
def top_ships(
    limite: int = 10, tipo: str | None = None, anio: int | None = None, db: Session = Depends(get_session)
):
    return [
        {"nombre": n, "total": t} for n, t in stats_module.top_ships(db, limite, tipo=tipo, anio=anio)
    ]


@router.get("/palabras-por-mes", response_model=list[PeriodoPalabras])
def palabras_por_mes(anio: int | None = None, db: Session = Depends(get_session)):
    return stats_module.palabras_leidas_por_mes(db, anio)


@router.get("/palabras-por-anio", response_model=list[PeriodoPalabras])
def palabras_por_anio(db: Session = Depends(get_session)):
    return stats_module.palabras_leidas_por_anio(db)


@router.get("/distribucion-longitud")
def distribucion_longitud(db: Session = Depends(get_session)):
    return [{"bucket": b, "total": t} for b, t in stats_module.distribucion_longitud(db)]


@router.get("/ratio-wip-completos")
def ratio_wip_completos(db: Session = Depends(get_session)):
    return stats_module.ratio_wip_vs_completos(db)


@router.get("/estado-lectura")
def estado_lectura(db: Session = Depends(get_session)):
    return stats_module.conteo_por_estado_lectura(db)


@router.get("/relecturas")
def relecturas(limite: int = 10, db: Session = Depends(get_session)):
    return {
        "total": stats_module.total_relecturas(db),
        "top_fics": [
            {"titulo": t, "relecturas": r} for t, r in stats_module.relecturas_por_fic(db, limite)
        ],
    }


@router.get("/wrapped")
def wrapped(anio: int | None = None, db: Session = Depends(get_session)):
    return stats_module.wrapped(db, anio=anio)


@router.get("/rating-por-fandom")
def rating_por_fandom(minimo_resenas: int = 1, db: Session = Depends(get_session)):
    return [
        {"fandom": f, "promedio": round(p, 2), "total_resenas": tr}
        for f, p, tr in stats_module.promedio_rating_por_fandom(db, minimo_resenas)
    ]
