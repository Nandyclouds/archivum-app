import { getToken, clearToken } from "./auth";

// Vacío = mismo origen desde el que se sirvió la página. Funciona tanto en
// localhost:8000 como en la URL de Tailscale, porque FastAPI sirve la API y
// el frontend juntos (ver app/main.py). En dev con `npm run dev` (puerto
// 5173, distinto origen que la API) se pisa con VITE_API_URL en
// frontend/.env.development.
const BASE_URL = import.meta.env.VITE_API_URL || "";
// Todo bajo /api (ver app/main.py): así /fics/14 nunca es ambiguo entre "la
// pantalla del fic" (React Router) y "el JSON del fic" (backend).
const API_BASE = `${BASE_URL}/api`;

async function request(path, options = {}) {
  const token = getToken();
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(token ? { "X-Archivum-Token": token } : {}),
    },
    ...options,
  });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = body.detail ?? JSON.stringify(body);
    } catch {
      // sin body legible, nos quedamos con statusText
    }
    if (response.status === 401) {
      // Solo si HABÍA un token: significa que ya no sirve (sesión vencida),
      // así que lo tiramos y recargamos para que AuthGate pida uno nuevo. Sin
      // token no hay nada que limpiar — es un login fallido o una pantalla
      // sin iniciar sesión todavía, y eso lo maneja quien llamó.
      if (token) {
        clearToken();
        window.location.reload();
      }
    }
    throw new Error(`${response.status}: ${detail}`);
  }
  if (response.status === 204) return null;
  return response.json();
}

function buildQuery(params) {
  const query = new URLSearchParams();
  for (const [clave, valor] of Object.entries(params)) {
    if (valor === null || valor === undefined || valor === "") continue;
    if (Array.isArray(valor)) {
      for (const v of valor) query.append(clave, v);
    } else {
      query.append(clave, valor);
    }
  }
  return query;
}

export const api = {
  auth: {
    login: (email, password) =>
      request("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
    registro: (email, password, codigoInvitacion) =>
      request("/auth/registro", {
        method: "POST",
        body: JSON.stringify({ email, password, codigo_invitacion: codigoInvitacion }),
      }),
    logout: () => request("/auth/logout", { method: "POST" }),
    yo: () => request("/auth/yo"),
    invitaciones: {
      list: () => request("/auth/invitaciones"),
      create: () => request("/auth/invitaciones", { method: "POST" }),
    },
    ao3Credenciales: {
      actualizar: (ao3Username, ao3Password) =>
        request("/auth/ao3-credenciales", {
          method: "PUT",
          body: JSON.stringify({ ao3_username: ao3Username, ao3_password: ao3Password }),
        }),
      borrar: () => request("/auth/ao3-credenciales", { method: "DELETE" }),
    },
    ao3SessionCookie: {
      actualizar: (cookie) =>
        request("/auth/ao3-session-cookie", {
          method: "PUT",
          body: JSON.stringify({ ao3_session_cookie: cookie }),
        }),
      borrar: () => request("/auth/ao3-session-cookie", { method: "DELETE" }),
    },
  },
  fics: {
    list: (params = {}) => request(`/fics?${buildQuery(params)}`),
    get: (id) => request(`/fics/${id}`),
    opcionesFiltro: () => request("/fics/opciones-filtro"),
    // Fics que no vienen de AO3 (origen="manual") — ver POST/PATCH /fics.
    crearManual: (payload) => request("/fics", { method: "POST", body: JSON.stringify(payload) }),
    actualizarManual: (id, payload) =>
      request(`/fics/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  },
  ao3: {
    // Síncrono: tarda ~10s reales (login + fetch, con el rate limit de 4s
    // entre peticiones a AO3 de por medio) — es intencional, no un timeout
    // a arreglar. Para algo que puede tardar minutos (bookmarks, EPUB)
    // usar api.sync.trigger en su lugar, que corre en segundo plano.
    importarPorUrl: (url, force = false) =>
      request("/ao3/import-fic", { method: "POST", body: JSON.stringify({ url, force }) }),
    descargarEpub: (ficId) => request(`/fics/${ficId}/download-epub`, { method: "POST" }),
  },
  sync: {
    // Corre en segundo plano del lado del servidor. Es asíncrono: esto
    // solo confirma que arrancó, no que ya terminó — tarda entre segundos
    // y minutos según el modo.
    trigger: (modo, { url, ao3Id } = {}) =>
      request("/sync/trigger", {
        method: "POST",
        body: JSON.stringify({ modo, url, ao3_id: ao3Id }),
      }),
  },
  lecturas: {
    create: (ficId, payload) =>
      request(`/fics/${ficId}/lecturas`, { method: "POST", body: JSON.stringify(payload) }),
    update: (ficId, lecturaId, payload) =>
      request(`/fics/${ficId}/lecturas/${lecturaId}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    remove: (ficId, lecturaId) =>
      request(`/fics/${ficId}/lecturas/${lecturaId}`, { method: "DELETE" }),
  },
  resenas: {
    create: (ficId, payload) =>
      request(`/fics/${ficId}/resenas`, { method: "POST", body: JSON.stringify(payload) }),
    update: (ficId, resenaId, payload) =>
      request(`/fics/${ficId}/resenas/${resenaId}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    imagenUrl: (ficId, resenaId, imagenId) => {
      const token = getToken();
      const query = token ? `?token=${encodeURIComponent(token)}` : "";
      return `${API_BASE}/fics/${ficId}/resenas/${resenaId}/imagenes/${imagenId}${query}`;
    },
    subirImagen: async (ficId, resenaId, archivo) => {
      const formData = new FormData();
      formData.append("archivo", archivo);
      const token = getToken();
      const response = await fetch(`${API_BASE}/fics/${ficId}/resenas/${resenaId}/imagenes`, {
        method: "POST",
        headers: token ? { "X-Archivum-Token": token } : {},
        body: formData,
      });
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(`${response.status}: ${body.detail ?? response.statusText}`);
      }
      return response.json();
    },
    borrarImagen: (ficId, resenaId, imagenId) =>
      request(`/fics/${ficId}/resenas/${resenaId}/imagenes/${imagenId}`, { method: "DELETE" }),
  },
  colecciones: {
    list: () => request("/colecciones"),
    get: (id) => request(`/colecciones/${id}`),
    create: (payload) => request("/colecciones", { method: "POST", body: JSON.stringify(payload) }),
    update: (id, payload) =>
      request(`/colecciones/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
    remove: (id) => request(`/colecciones/${id}`, { method: "DELETE" }),
    addFic: (id, ficId) => request(`/colecciones/${id}/fics/${ficId}`, { method: "PUT" }),
    removeFic: (id, ficId) => request(`/colecciones/${id}/fics/${ficId}`, { method: "DELETE" }),
  },
  etiquetas: {
    list: () => request("/etiquetas"),
    remove: (id) => request(`/etiquetas/${id}`, { method: "DELETE" }),
    addToFic: (ficId, nombre) =>
      request(`/fics/${ficId}/etiquetas`, { method: "POST", body: JSON.stringify({ nombre }) }),
    removeFromFic: (ficId, etiquetaId) =>
      request(`/fics/${ficId}/etiquetas/${etiquetaId}`, { method: "DELETE" }),
  },
  novedades: {
    list: (soloNoLeidas = true) => request(`/novedades?${buildQuery({ solo_no_leidas: soloNoLeidas })}`),
    marcarLeida: (id) => request(`/novedades/${id}/marcar-leida`, { method: "POST" }),
    marcarTodasLeidas: () => request("/novedades/marcar-todas-leidas", { method: "POST" }),
  },
  archivos: {
    list: () => request("/archivos"),
    remove: (archivoId) => request(`/archivos/${archivoId}`, { method: "DELETE" }),
    contenidoUrl: (archivoId) => {
      const token = getToken();
      const query = token ? `?token=${encodeURIComponent(token)}` : "";
      return `${API_BASE}/archivos/${archivoId}/contenido${query}`;
    },
  },
  importLog: {
    list: (limit = 20) => request(`/import-log?limit=${limit}`),
  },
  perfil: {
    get: () => request("/perfil"),
    imagenUrl: (tipo) => {
      const token = getToken();
      const query = token ? `?token=${encodeURIComponent(token)}` : "";
      return `${API_BASE}/perfil/imagen/${tipo}${query}`;
    },
    subirImagen: async (tipo, archivo) => {
      const formData = new FormData();
      formData.append("archivo", archivo);
      const token = getToken();
      const response = await fetch(`${API_BASE}/perfil/${tipo}`, {
        method: "POST",
        headers: token ? { "X-Archivum-Token": token } : {},
        body: formData,
      });
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(`${response.status}: ${body.detail ?? response.statusText}`);
      }
      return response.json();
    },
    subirGif: async (indice, archivo) => {
      const formData = new FormData();
      formData.append("archivo", archivo);
      const token = getToken();
      const response = await fetch(`${API_BASE}/perfil/gif/${indice}`, {
        method: "POST",
        headers: token ? { "X-Archivum-Token": token } : {},
        body: formData,
      });
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(`${response.status}: ${body.detail ?? response.statusText}`);
      }
      return response.json();
    },
    borrarGif: (indice) => request(`/perfil/gif/${indice}`, { method: "DELETE" }),
    actualizarCita: (cita_texto, cita_fuente) =>
      request("/perfil", { method: "PATCH", body: JSON.stringify({ cita_texto, cita_fuente }) }),
    actualizarIdentidad: (nombre_usuario, handle, pronombres, insignia, bio) =>
      request("/perfil", {
        method: "PATCH",
        body: JSON.stringify({ nombre_usuario, handle, pronombres, insignia, bio }),
      }),
    actualizarPosicion: (tipo, x, y) =>
      request(`/perfil/posicion/${tipo}`, { method: "PUT", body: JSON.stringify({ x, y }) }),
    favoritos: {
      list: () => request("/perfil/favoritos"),
      add: (ficId) =>
        request("/perfil/favoritos", { method: "POST", body: JSON.stringify({ fic_id: ficId }) }),
      remove: (ficId) => request(`/perfil/favoritos/${ficId}`, { method: "DELETE" }),
      setDestacados: (ficIds) =>
        request("/perfil/favoritos/destacados", {
          method: "PUT",
          body: JSON.stringify({ fic_ids: ficIds }),
        }),
      setIlustracion: (ficId, tipo) =>
        request(`/perfil/favoritos/${ficId}/ilustracion`, { method: "PUT", body: JSON.stringify({ tipo }) }),
      subirImagen: async (ficId, archivo) => {
        const formData = new FormData();
        formData.append("archivo", archivo);
        const token = getToken();
        const response = await fetch(`${API_BASE}/perfil/favoritos/${ficId}/imagen`, {
          method: "POST",
          headers: token ? { "X-Archivum-Token": token } : {},
          body: formData,
        });
        if (!response.ok) {
          const body = await response.json().catch(() => ({}));
          throw new Error(`${response.status}: ${body.detail ?? response.statusText}`);
        }
        return response.json();
      },
      imagenUrl: (ficId) => {
        const token = getToken();
        const query = token ? `?token=${encodeURIComponent(token)}` : "";
        return `${API_BASE}/perfil/imagen/favorito/${ficId}${query}`;
      },
    },
  },
  recomendaciones: {
    list: () => request("/recomendaciones"),
    create: (payload) => request("/recomendaciones", { method: "POST", body: JSON.stringify(payload) }),
    remove: (id) => request(`/recomendaciones/${id}`, { method: "DELETE" }),
    quitarFic: (id, ficId) => request(`/recomendaciones/${id}/fics/${ficId}`, { method: "DELETE" }),
    // Pública (ver app/main.py) — no manda el token, o lo manda y no importa:
    // este endpoint no lo exige.
    get: (token) => request(`/recomendaciones/${token}`),
    // También pública, por el mismo motivo — la copia archivada de un fic
    // puntual de la lista, para cuando AO3 está caído.
    copiaArchivadaUrl: (token, ficId) => `${API_BASE}/recomendaciones/${token}/fics/${ficId}/contenido`,
    // Esta sí pide login: agrega fics de la lista a la biblioteca de quien
    // la abre (si ya tiene cuenta en la app).
    importar: (token, ficIds) =>
      request(`/recomendaciones/${token}/importar`, {
        method: "POST",
        body: JSON.stringify({ fic_ids: ficIds }),
      }),
  },
  stats: {
    resumen: (anio) => request(`/stats/resumen${anio ? `?anio=${anio}` : ""}`),
    topFandoms: (limite = 10, anio) =>
      request(`/stats/top-fandoms?${new URLSearchParams({ limite, ...(anio ? { anio } : {}) })}`),
    topShips: (limite = 10, tipo, anio) =>
      request(
        `/stats/top-ships?${new URLSearchParams({
          limite,
          ...(tipo ? { tipo } : {}),
          ...(anio ? { anio } : {}),
        })}`
      ),
    palabrasPorMes: (anio) =>
      request(`/stats/palabras-por-mes${anio ? `?anio=${anio}` : ""}`),
    palabrasPorAnio: () => request("/stats/palabras-por-anio"),
    distribucionLongitud: () => request("/stats/distribucion-longitud"),
    ratioWipCompletos: () => request("/stats/ratio-wip-completos"),
    calendarioRacha: (dias = 35) => request(`/stats/calendario-racha?dias=${dias}`),
    estadoLectura: () => request("/stats/estado-lectura"),
    relecturas: (limite = 10) => request(`/stats/relecturas?limite=${limite}`),
    ratingPorFandom: () => request("/stats/rating-por-fandom"),
    wrapped: (anio) => request(`/stats/wrapped${anio ? `?anio=${anio}` : ""}`),
    // Botón "Leí hoy" en Perfil, para que la racha cuente los días en que
    // seguís leyendo un fic largo que todavía no terminaste.
    marcarDiaLectura: (fecha) =>
      request("/stats/dias-lectura", { method: "POST", body: JSON.stringify({ fecha: fecha ?? null }) }),
    desmarcarDiaLectura: (fecha) => request(`/stats/dias-lectura/${fecha}`, { method: "DELETE" }),
  },
  masivo: {
    colecciones: (ficIds, coleccionId) =>
      request("/masivo/colecciones", {
        method: "POST",
        body: JSON.stringify({ fic_ids: ficIds, coleccion_id: coleccionId }),
      }),
    etiquetas: (ficIds, nombre) =>
      request("/masivo/etiquetas", { method: "POST", body: JSON.stringify({ fic_ids: ficIds, nombre }) }),
    lecturas: (ficIds, estado) =>
      request("/masivo/lecturas", { method: "POST", body: JSON.stringify({ fic_ids: ficIds, estado }) }),
  },
  emojis: {
    list: () => request("/emojis"),
    create: async (nombre, archivo) => {
      const formData = new FormData();
      formData.append("nombre", nombre);
      formData.append("archivo", archivo);
      const token = getToken();
      const response = await fetch(`${API_BASE}/emojis`, {
        method: "POST",
        headers: token ? { "X-Archivum-Token": token } : {},
        body: formData,
      });
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(`${response.status}: ${body.detail ?? response.statusText}`);
      }
      return response.json();
    },
    remove: (id) => request(`/emojis/${id}`, { method: "DELETE" }),
    imagenUrl: (id) => {
      const token = getToken();
      const query = token ? `?token=${encodeURIComponent(token)}` : "";
      return `${API_BASE}/emojis/${id}/imagen${query}`;
    },
  },
};
