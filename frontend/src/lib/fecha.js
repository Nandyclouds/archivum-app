// Fecha corta "para humanos" en vez del .toLocaleString() crudo del
// navegador (que incluye segundos y es ilegible de un vistazo): "hace 5
// minutos", "Hoy, 11:48", "Ayer, 9:03" o, más atrás, "29 nov" / "29 nov 2025"
// si no es de este año.
export function fechaCorta(fechaIso, idioma) {
  const fecha = new Date(fechaIso);
  const ahora = new Date();
  const locale = idioma === "en" ? "en-US" : "es-419";

  const diffMin = Math.round((ahora - fecha) / 60000);
  if (diffMin < 1) return idioma === "en" ? "Just now" : "Recién";
  if (diffMin < 60) {
    return new Intl.RelativeTimeFormat(locale, { numeric: "auto" }).format(-diffMin, "minute");
  }

  const hora = fecha.toLocaleTimeString(locale, { hour: "numeric", minute: "2-digit" });
  if (fecha.toDateString() === ahora.toDateString()) {
    return idioma === "en" ? `Today, ${hora}` : `Hoy, ${hora}`;
  }
  const ayer = new Date(ahora);
  ayer.setDate(ahora.getDate() - 1);
  if (fecha.toDateString() === ayer.toDateString()) {
    return idioma === "en" ? `Yesterday, ${hora}` : `Ayer, ${hora}`;
  }

  const mismoAnio = fecha.getFullYear() === ahora.getFullYear();
  return fecha.toLocaleDateString(locale, { day: "numeric", month: "short", year: mismoAnio ? undefined : "numeric" });
}
