import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { SlidersHorizontal, Check, Star, X } from "lucide-react";
import { useFetch } from "../lib/useFetch";
import { api } from "../lib/api";
import { Cargando, ErrorCarga, Vacio } from "../components/EstadoCarga";
import { ConEmoji } from "../components/ConEmoji";
import { ImportarPorUrl } from "../components/ImportarPorUrl";
import { AgregarFicManual } from "../components/AgregarFicManual";
import { MultiSelect } from "../components/MultiSelect";
import { SelectorDesplegable } from "../components/SelectorDesplegable";
import { FilaFicSeleccionable } from "../components/FilaFicSeleccionable";
import { ResumenFic } from "../components/ResumenFic";
import { BarraAccionesMasivas } from "../components/BarraAccionesMasivas";
import { useSeleccionMultiple } from "../lib/useSeleccionMultiple";

export function Buscar() {
  const { t } = useTranslation();
  const [searchParams, setSearchParams] = useSearchParams();
  const [filtrosAbiertos, setFiltrosAbiertos] = useState(false);
  const { seleccion, activa: seleccionActiva, activar, alternar, limpiar, seleccionarTodos } = useSeleccionMultiple();
  const q = searchParams.get("q") || "";
  const fandom = searchParams.get("fandom") || "";
  const ship = searchParams.getAll("ship");
  const etiqueta = searchParams.get("etiqueta") || "";
  const personaje = searchParams.getAll("personaje");
  const tag = searchParams.getAll("tag");
  const rating = searchParams.get("rating") || "";
  const warning = searchParams.get("warning") || "";
  const categoria = searchParams.get("categoria") || "";
  const idioma = searchParams.get("idioma") || "";
  const estado = searchParams.get("estado") || "";
  const completo = searchParams.get("completo"); // "true" | "false" | null
  const conNota = searchParams.get("con_nota") === "1";
  const anio = searchParams.get("anio") || "";
  const ratingExacto = searchParams.get("rating_exacto") || "";
  const coleccionId = searchParams.get("coleccion") || "";
  const hizoLlorar = searchParams.get("hizo_llorar") === "1";
  const esRelectura = searchParams.get("es_relectura") === "1";
  const conResena = searchParams.get("con_resena"); // "true" | "false" | null
  const leidoDesde = searchParams.get("leido_desde") || "";
  const leidoHasta = searchParams.get("leido_hasta") || "";
  const agregadoDesde = searchParams.get("agregado_desde") || "";
  const agregadoHasta = searchParams.get("agregado_hasta") || "";

  function setFiltro(clave, valor) {
    const next = new URLSearchParams(searchParams);
    if (valor) next.set(clave, valor);
    else next.delete(clave);
    setSearchParams(next, { replace: true });
  }

  function setFiltroMulti(clave, valores) {
    const next = new URLSearchParams(searchParams);
    next.delete(clave);
    for (const v of valores) next.append(clave, v);
    setSearchParams(next, { replace: true });
  }

  const fandoms = useFetch(() => api.stats.topFandoms(30), [], "buscar-top-fandoms");
  const etiquetas = useFetch(() => api.etiquetas.list(), [], "buscar-etiquetas");
  const opciones = useFetch(() => api.fics.opcionesFiltro(), [], "buscar-opciones-filtro");
  const colecciones = useFetch(() => api.colecciones.list(), [], "buscar-colecciones");
  const fics = useFetch(
    () =>
      api.fics.list({
        q,
        fandom,
        ship,
        etiqueta,
        personaje,
        tag,
        rating,
        warning,
        categoria,
        idioma,
        estado,
        anio,
        rating_exacto: ratingExacto,
        coleccion: coleccionId,
        leido_desde: leidoDesde,
        leido_hasta: leidoHasta,
        agregado_desde: agregadoDesde,
        agregado_hasta: agregadoHasta,
        ...(completo !== null ? { completo } : {}),
        ...(conNota ? { con_nota: true } : {}),
        ...(hizoLlorar ? { hizo_llorar: true } : {}),
        ...(esRelectura ? { es_relectura: true } : {}),
        ...(conResena !== null ? { con_resena: conResena } : {}),
        limit: 1000,
      }),
    [
      q,
      fandom,
      ship.join(","),
      etiqueta,
      personaje.join(","),
      tag.join(","),
      rating,
      warning,
      categoria,
      idioma,
      estado,
      completo,
      conNota,
      anio,
      ratingExacto,
      coleccionId,
      leidoDesde,
      leidoHasta,
      agregadoDesde,
      agregadoHasta,
      hizoLlorar,
      esRelectura,
      conResena,
    ]
  );

  // Un chip removible por cada filtro activo (los multivaluados — ship,
  // personaje, tag — aportan un chip por valor) — así el cajón de filtros
  // puede quedar cerrado y de todas formas se ve, y se puede sacar, todo lo
  // que está aplicado ahora mismo.
  const chips = [
    fandom && { id: "fandom", label: fandom, quitar: () => setFiltro("fandom", "") },
    ...ship.map((v) => ({
      id: `ship:${v}`,
      label: v,
      quitar: () => setFiltroMulti("ship", ship.filter((s) => s !== v)),
    })),
    ...personaje.map((v) => ({
      id: `personaje:${v}`,
      label: v,
      quitar: () => setFiltroMulti("personaje", personaje.filter((s) => s !== v)),
    })),
    ...tag.map((v) => ({
      id: `tag:${v}`,
      label: v,
      quitar: () => setFiltroMulti("tag", tag.filter((s) => s !== v)),
    })),
    etiqueta && { id: "etiqueta", label: `#${etiqueta}`, quitar: () => setFiltro("etiqueta", "") },
    coleccionId && {
      id: "coleccion",
      label: colecciones.data?.find((c) => String(c.id) === coleccionId)?.nombre ?? coleccionId,
      quitar: () => setFiltro("coleccion", ""),
    },
    rating && { id: "rating", label: rating, quitar: () => setFiltro("rating", "") },
    warning && { id: "warning", label: warning, quitar: () => setFiltro("warning", "") },
    categoria && { id: "categoria", label: categoria, quitar: () => setFiltro("categoria", "") },
    idioma && { id: "idioma", label: idioma, quitar: () => setFiltro("idioma", "") },
    estado && {
      id: "estado",
      label: t(`buscar.estadoLabel.${estado}`, estado),
      quitar: () => setFiltro("estado", ""),
    },
    completo !== null && {
      id: "completo",
      label: completo === "true" ? t("buscar.completos") : t("buscar.wip"),
      quitar: () => setFiltro("completo", ""),
    },
    conResena !== null && {
      id: "conResena",
      label: conResena === "true" ? t("buscar.conResena") : t("buscar.sinResena"),
      quitar: () => setFiltro("con_resena", ""),
    },
    ratingExacto && {
      id: "ratingExacto",
      label: t("buscar.ratingExacto", { count: Number(ratingExacto) }),
      quitar: () => setFiltro("rating_exacto", ""),
    },
    conNota && { id: "conNota", label: t("buscar.conNota"), quitar: () => setFiltro("con_nota", "") },
    hizoLlorar && { id: "hizoLlorar", label: t("buscar.hizoLlorar"), quitar: () => setFiltro("hizo_llorar", "") },
    esRelectura && { id: "esRelectura", label: t("buscar.esRelectura"), quitar: () => setFiltro("es_relectura", "") },
    anio && { id: "anio", label: anio, quitar: () => setFiltro("anio", "") },
    (leidoDesde || leidoHasta) && {
      id: "leido",
      label: `${t("buscar.leidoEntre")}: ${leidoDesde || "…"} → ${leidoHasta || "…"}`,
      quitar: () => {
        setFiltro("leido_desde", "");
        setFiltro("leido_hasta", "");
      },
    },
    (agregadoDesde || agregadoHasta) && {
      id: "agregado",
      label: `${t("buscar.agregadoEntre")}: ${agregadoDesde || "…"} → ${agregadoHasta || "…"}`,
      quitar: () => {
        setFiltro("agregado_desde", "");
        setFiltro("agregado_hasta", "");
      },
    },
  ].filter(Boolean);

  return (
    <div>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 10 }}>
        <ImportarPorUrl />
        <AgregarFicManual onAgregado={fics.reload} />
      </div>

      <div style={{ display: "flex", gap: 8, marginBottom: 10 }}>
        <input
          className="arv-input"
          placeholder={t("buscar.buscarPlaceholder")}
          value={q}
          onChange={(e) => setFiltro("q", e.target.value)}
          style={{ flex: 1, minWidth: 0 }}
        />
        <button
          type="button"
          className={`arv-filtros-toggle${chips.length > 0 ? " arv-filtros-toggle-activo" : ""}`}
          onClick={() => setFiltrosAbiertos((v) => !v)}
        >
          <SlidersHorizontal size={15} />
          {t("buscar.filtros")}
          {chips.length > 0 && <span className="arv-filtros-badge">{chips.length}</span>}
        </button>
      </div>

      {chips.length > 0 && (
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 10, alignItems: "center" }}>
          {chips.map((chip) => (
            <button type="button" key={chip.id} className="arv-tag arv-tag-accent-2" onClick={chip.quitar}>
              {chip.label}
              <X size={11} />
            </button>
          ))}
          <button
            type="button"
            className="arv-tag"
            style={{ background: "var(--color-surface-2)", color: "var(--color-text-muted)" }}
            onClick={() => {
              setSearchParams({ ...(q ? { q } : {}) }, { replace: true });
            }}
          >
            {t("buscar.limpiar")}
          </button>
        </div>
      )}

      {filtrosAbiertos && (
        <div className="arv-filtros-panel">
          <div className="arv-filtros-grupo">
            <p className="arv-filtros-grupo-titulo">{t("buscar.grupoHistoria")}</p>
            <div style={{ marginBottom: 8 }}>
              <SelectorDesplegable
                placeholder={t("buscar.fandom")}
                valor={fandom}
                etiquetaValor={fandom}
                opciones={(fandoms.data ?? []).map((f) => ({ valor: f.nombre, etiqueta: f.nombre, total: f.total }))}
                onChange={(v) => setFiltro("fandom", v)}
                renderOpcion={(o) => (
                  <>
                    <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {o.etiqueta}
                    </span>
                    <span className="arv-muted" style={{ flex: "none" }}>
                      {o.total}
                    </span>
                  </>
                )}
              />
            </div>
            <div style={{ marginBottom: 8 }}>
              <MultiSelect
                opciones={opciones.data?.ships}
                seleccionados={ship}
                onChange={(v) => setFiltroMulti("ship", v)}
                placeholder={t("buscar.relationshipPlaceholder")}
              />
            </div>
            <MultiSelect
              opciones={opciones.data?.personajes}
              seleccionados={personaje}
              onChange={(v) => setFiltroMulti("personaje", v)}
              placeholder={t("buscar.personajePlaceholder")}
            />
          </div>

          <div className="arv-filtros-grupo">
            <p className="arv-filtros-grupo-titulo">{t("buscar.grupoClasificacion")}</p>
            <div style={{ display: "flex", gap: 8, marginBottom: 8 }}>
              <select
                className="arv-input"
                style={{ flex: 1, minWidth: 0 }}
                value={rating}
                onChange={(e) => setFiltro("rating", e.target.value)}
              >
                <option value="">{t("buscar.rating")}</option>
                {opciones.data?.ratings.map((r) => (
                  <option value={r} key={r}>
                    {r}
                  </option>
                ))}
              </select>
              <select
                className="arv-input"
                style={{ flex: 1, minWidth: 0 }}
                value={warning}
                onChange={(e) => setFiltro("warning", e.target.value)}
              >
                <option value="">{t("buscar.warnings")}</option>
                {opciones.data?.warnings.map((w) => (
                  <option value={w} key={w}>
                    {w}
                  </option>
                ))}
              </select>
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              <select
                className="arv-input"
                style={{ flex: 1, minWidth: 0 }}
                value={categoria}
                onChange={(e) => setFiltro("categoria", e.target.value)}
              >
                <option value="">{t("buscar.categoria")}</option>
                {opciones.data?.categorias.map((c) => (
                  <option value={c} key={c}>
                    {c}
                  </option>
                ))}
              </select>
              <select
                className="arv-input"
                style={{ flex: 1, minWidth: 0 }}
                value={idioma}
                onChange={(e) => setFiltro("idioma", e.target.value)}
              >
                <option value="">{t("buscar.idioma")}</option>
                {opciones.data?.idiomas.map((i) => (
                  <option value={i} key={i}>
                    {i}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="arv-filtros-grupo">
            <p className="arv-filtros-grupo-titulo">{t("buscar.grupoArchivo")}</p>
            <div style={{ marginBottom: 8 }}>
              <MultiSelect
                opciones={opciones.data?.tags}
                seleccionados={tag}
                onChange={(v) => setFiltroMulti("tag", v)}
                placeholder={t("buscar.tagPlaceholder")}
              />
            </div>
            {etiquetas.data?.length > 0 && (
              <div style={{ marginBottom: 8 }}>
                <SelectorDesplegable
                  placeholder={t("buscar.etiqueta")}
                  valor={etiqueta}
                  etiquetaValor={`#${etiqueta}`}
                  opciones={etiquetas.data.map((et) => ({ valor: et.nombre, etiqueta: `#${et.nombre}` }))}
                  onChange={(v) => setFiltro("etiqueta", v)}
                />
              </div>
            )}
            {colecciones.data?.length > 0 && (
              <SelectorDesplegable
                placeholder={t("buscar.coleccion")}
                valor={coleccionId}
                etiquetaValor={colecciones.data.find((c) => String(c.id) === coleccionId)?.nombre}
                opciones={colecciones.data.map((c) => ({ valor: String(c.id), etiqueta: c.nombre }))}
                onChange={(v) => setFiltro("coleccion", v)}
              />
            )}
          </div>

          <div className="arv-filtros-fila" style={{ flexDirection: "column", alignItems: "flex-start", gap: 8 }}>
            <span className="arv-muted">{t("buscar.estado")}</span>
            <div className="arv-segmentado" style={{ width: "fit-content" }}>
              <button className={completo === null ? "active" : ""} onClick={() => setFiltro("completo", "")}>
                {t("buscar.todos")}
              </button>
              <button className={completo === "true" ? "active" : ""} onClick={() => setFiltro("completo", "true")}>
                {t("buscar.completos")}
              </button>
              <button className={completo === "false" ? "active" : ""} onClick={() => setFiltro("completo", "false")}>
                {t("buscar.wip")}
              </button>
            </div>
          </div>

          <div className="arv-filtros-fila" style={{ flexDirection: "column", alignItems: "flex-start", gap: 8 }}>
            <span className="arv-muted">{t("buscar.resena")}</span>
            <div className="arv-segmentado" style={{ width: "fit-content" }}>
              <button className={conResena === null ? "active" : ""} onClick={() => setFiltro("con_resena", "")}>
                {t("buscar.todos")}
              </button>
              <button
                className={conResena === "true" ? "active" : ""}
                onClick={() => setFiltro("con_resena", "true")}
              >
                {t("buscar.conResena")}
              </button>
              <button
                className={conResena === "false" ? "active" : ""}
                onClick={() => setFiltro("con_resena", "false")}
              >
                {t("buscar.sinResena")}
              </button>
            </div>
          </div>

          <div className="arv-filtros-fila" style={{ flexDirection: "column", alignItems: "flex-start", gap: 8 }}>
            <span className="arv-muted">{t("buscar.puntajeExacto")}</span>
            <div style={{ display: "inline-flex", gap: 1 }}>
              {[1, 2, 3, 4, 5].map((n) => {
                const llenado = ratingExacto
                  ? Math.round(Math.max(0, Math.min(1, Number(ratingExacto) - (n - 1))) * 100)
                  : 0;

                function elegir(e) {
                  const rect = e.currentTarget.getBoundingClientRect();
                  const esMitad = e.clientX - rect.left < rect.width / 2;
                  const valor = n - 1 + (esMitad ? 0.5 : 1);
                  setFiltro("rating_exacto", Number(ratingExacto) === valor ? "" : String(valor));
                }

                return (
                  <button
                    key={n}
                    type="button"
                    onClick={elegir}
                    aria-label={t("buscar.ratingExacto", { count: n })}
                    title={t("buscar.ratingExacto", { count: n })}
                    style={{
                      border: "none",
                      background: "transparent",
                      cursor: "pointer",
                      padding: 2,
                      color: "var(--color-border)",
                      display: "inline-flex",
                    }}
                  >
                    <span style={{ position: "relative", display: "inline-flex" }}>
                      <Star size={19} />
                      {llenado > 0 && (
                        <span
                          style={{
                            position: "absolute",
                            top: 0,
                            left: 0,
                            overflow: "hidden",
                            width: `${llenado}%`,
                            color: "var(--color-accent)",
                          }}
                        >
                          <Star size={19} fill="currentColor" />
                        </span>
                      )}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="arv-filtros-fila" style={{ flexDirection: "column", alignItems: "flex-start", gap: 8 }}>
            <span className="arv-muted">{t("buscar.leidoEntre")}</span>
            <div style={{ display: "flex", gap: 8 }}>
              <input
                type="date"
                className="arv-input"
                style={{ flex: 1, minWidth: 0 }}
                value={leidoDesde}
                onChange={(e) => setFiltro("leido_desde", e.target.value)}
              />
              <input
                type="date"
                className="arv-input"
                style={{ flex: 1, minWidth: 0 }}
                value={leidoHasta}
                onChange={(e) => setFiltro("leido_hasta", e.target.value)}
              />
            </div>
          </div>

          <div className="arv-filtros-fila" style={{ flexDirection: "column", alignItems: "flex-start", gap: 8 }}>
            <span className="arv-muted">{t("buscar.agregadoEntre")}</span>
            <div style={{ display: "flex", gap: 8 }}>
              <input
                type="date"
                className="arv-input"
                style={{ flex: 1, minWidth: 0 }}
                value={agregadoDesde}
                onChange={(e) => setFiltro("agregado_desde", e.target.value)}
              />
              <input
                type="date"
                className="arv-input"
                style={{ flex: 1, minWidth: 0 }}
                value={agregadoHasta}
                onChange={(e) => setFiltro("agregado_hasta", e.target.value)}
              />
            </div>
          </div>

          <div className="arv-filtros-fila">
            <button
              type="button"
              className={`arv-filtros-checkbox${conNota ? " arv-filtros-checkbox-activo" : ""}`}
              onClick={() => setFiltro("con_nota", conNota ? "" : "1")}
            >
              <span className="arv-filtros-checkbox-caja">{conNota && <Check size={12} strokeWidth={3} />}</span>
              {t("buscar.conNota")}
            </button>
          </div>
          <div className="arv-filtros-fila">
            <button
              type="button"
              className={`arv-filtros-checkbox${hizoLlorar ? " arv-filtros-checkbox-activo" : ""}`}
              onClick={() => setFiltro("hizo_llorar", hizoLlorar ? "" : "1")}
            >
              <span className="arv-filtros-checkbox-caja">{hizoLlorar && <Check size={12} strokeWidth={3} />}</span>
              {t("buscar.hizoLlorar")}
            </button>
          </div>
          <div className="arv-filtros-fila">
            <button
              type="button"
              className={`arv-filtros-checkbox${esRelectura ? " arv-filtros-checkbox-activo" : ""}`}
              onClick={() => setFiltro("es_relectura", esRelectura ? "" : "1")}
            >
              <span className="arv-filtros-checkbox-caja">{esRelectura && <Check size={12} strokeWidth={3} />}</span>
              {t("buscar.esRelectura")}
            </button>
          </div>
        </div>
      )}

      {fics.loading && <Cargando />}
      {fics.error && <ErrorCarga error={fics.error} onReintentar={fics.reload} />}
      {fics.data?.length === 0 && <Vacio>{t("buscar.sinResultados")}</Vacio>}

      <div className="arv-lista-revista" style={seleccionActiva ? { marginBottom: 90 } : undefined}>
        {fics.data?.map((fic) => (
          <FilaFicSeleccionable
            key={fic.id}
            ficId={fic.id}
            to={`/fics/${fic.id}`}
            seleccionActiva={seleccionActiva}
            seleccionado={seleccion.has(fic.id)}
            onLongPress={activar}
            onToggle={alternar}
          >
            <div style={{ minWidth: 0 }}>
              <div className="fandom">{fic.fandoms[0]?.nombre ?? t("common.sinFandom")}</div>
              <div className="titulo">{fic.titulo}</div>
              <ResumenFic texto={fic.summary} />
              {conNota && fic.nota_bookmark && (
                <ConEmoji
                  as="div"
                  className="arv-muted"
                  style={{
                    fontStyle: "italic",
                    fontSize: 12.5,
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                  }}
                >
                  “{fic.nota_bookmark}”
                </ConEmoji>
              )}
              {conResena === "true" && fic.resena_texto && (
                <ConEmoji
                  as="div"
                  className="arv-muted"
                  style={{
                    fontStyle: "italic",
                    fontSize: 12.5,
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                  }}
                >
                  “{fic.resena_texto}”
                </ConEmoji>
              )}
            </div>
            <div className="meta" style={{ textAlign: "right", whiteSpace: "nowrap" }}>
              {formatoCompacto(fic.word_count)}
              <br />
              {fic.estado_actual ? t(`buscar.estadoLabel.${fic.estado_actual}`, fic.estado_actual) : t("common.sinEstado")}
            </div>
          </FilaFicSeleccionable>
        ))}
      </div>

      {seleccionActiva && (
        <BarraAccionesMasivas
          seleccionIds={seleccion}
          onLimpiar={limpiar}
          todosLosIds={fics.data?.map((f) => f.id) ?? []}
          onSeleccionarTodos={seleccionarTodos}
          onAplicado={() => {
            limpiar();
            fics.reload();
          }}
        />
      )}
    </div>
  );
}

function formatoCompacto(numero) {
  if (numero >= 1_000) return `${(numero / 1_000).toFixed(1)}k`;
  return String(numero);
}
