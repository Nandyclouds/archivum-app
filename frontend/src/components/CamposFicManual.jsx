import { useTranslation } from "react-i18next";

// Campos para cargar/editar un fic que no viene de AO3 (ver AgregarFicManual
// y el bloque de edición en FicDetalle). `valores` es un objeto plano con
// strings para todo (los número/listas se separan recién al armar el
// payload, ver payloadDesdeValoresFicManual) — así el input de texto nunca
// pelea con el usuario mientras todavía está escribiendo.

export const RATINGS_AO3 = [
  "General Audiences",
  "Teen And Up Audiences",
  "Mature",
  "Explicit",
  "Not Rated",
];

export function valoresInicialesFicManual(fic = null) {
  if (!fic) {
    return {
      titulo: "",
      autor: "",
      url: "",
      fandoms: "",
      ships: "",
      chapters_published: "1",
      chapters_total: "",
      complete: false,
      word_count: "",
      rating: "",
      categorias: "",
      warnings: "",
    };
  }
  return {
    titulo: fic.titulo ?? "",
    autor: fic.autor ?? "",
    url: fic.url ?? "",
    fandoms: (fic.fandoms ?? []).map((f) => f.nombre).join(", "),
    ships: (fic.ships ?? []).map((s) => s.nombre).join(", "),
    chapters_published: String(fic.chapters_published ?? 1),
    chapters_total: fic.chapters_total != null ? String(fic.chapters_total) : "",
    complete: !!fic.complete,
    word_count: String(fic.word_count ?? 0),
    rating: fic.rating ?? "",
    categorias: (fic.categorias ?? []).join(", "),
    warnings: (fic.warnings ?? []).join(", "),
  };
}

function listaDesdeTexto(texto) {
  return texto
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

export function payloadDesdeValoresFicManual(valores) {
  return {
    titulo: valores.titulo.trim(),
    autor: valores.autor.trim(),
    url: valores.url.trim() || null,
    fandoms: listaDesdeTexto(valores.fandoms),
    ships: listaDesdeTexto(valores.ships),
    chapters_published: Number(valores.chapters_published) || 1,
    chapters_total: valores.chapters_total.trim() ? Number(valores.chapters_total) : null,
    complete: valores.complete,
    word_count: Number(valores.word_count) || 0,
    rating: valores.rating || null,
    categorias: listaDesdeTexto(valores.categorias),
    warnings: listaDesdeTexto(valores.warnings),
  };
}

export function CamposFicManual({ valores, set }) {
  const { t } = useTranslation();

  function campo(clave, valor) {
    set({ ...valores, [clave]: valor });
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
      <input
        className="arv-input"
        placeholder={t("ficManual.titulo")}
        value={valores.titulo}
        onChange={(e) => campo("titulo", e.target.value)}
      />
      <input
        className="arv-input"
        placeholder={t("ficManual.autor")}
        value={valores.autor}
        onChange={(e) => campo("autor", e.target.value)}
      />
      <input
        className="arv-input"
        placeholder={t("ficManual.urlPlaceholder")}
        value={valores.url}
        onChange={(e) => campo("url", e.target.value)}
      />
      <input
        className="arv-input"
        placeholder={t("ficManual.fandomsPlaceholder")}
        value={valores.fandoms}
        onChange={(e) => campo("fandoms", e.target.value)}
      />
      <input
        className="arv-input"
        placeholder={t("ficManual.shipsPlaceholder")}
        value={valores.ships}
        onChange={(e) => campo("ships", e.target.value)}
      />
      <div style={{ display: "flex", gap: 8 }}>
        <input
          className="arv-input"
          style={{ flex: 1 }}
          type="number"
          min="1"
          placeholder={t("ficManual.capitulosPublicados")}
          value={valores.chapters_published}
          onChange={(e) => campo("chapters_published", e.target.value)}
        />
        <input
          className="arv-input"
          style={{ flex: 1 }}
          type="number"
          min="1"
          placeholder={t("ficManual.capitulosTotales")}
          value={valores.chapters_total}
          onChange={(e) => campo("chapters_total", e.target.value)}
        />
      </div>
      <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13 }}>
        <input
          type="checkbox"
          checked={valores.complete}
          onChange={(e) => campo("complete", e.target.checked)}
        />
        {t("ficManual.completo")}
      </label>
      <input
        className="arv-input"
        type="number"
        min="0"
        placeholder={t("ficManual.palabras")}
        value={valores.word_count}
        onChange={(e) => campo("word_count", e.target.value)}
      />
      <select
        className="arv-input"
        value={valores.rating}
        onChange={(e) => campo("rating", e.target.value)}
      >
        <option value="">{t("ficManual.sinRating")}</option>
        {RATINGS_AO3.map((r) => (
          <option key={r} value={r}>
            {r}
          </option>
        ))}
      </select>
      <input
        className="arv-input"
        placeholder={t("ficManual.categoriasPlaceholder")}
        value={valores.categorias}
        onChange={(e) => campo("categorias", e.target.value)}
      />
      <input
        className="arv-input"
        placeholder={t("ficManual.warningsPlaceholder")}
        value={valores.warnings}
        onChange={(e) => campo("warnings", e.target.value)}
      />
    </div>
  );
}
