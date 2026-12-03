import { useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { RefreshCw } from "lucide-react";
import { useFetch } from "../lib/useFetch";
import { api } from "../lib/api";
import { fechaCorta } from "../lib/fecha";
import { Cargando, ErrorCarga, Vacio } from "../components/EstadoCarga";
import { InfoPopover } from "../components/InfoPopover";

const MODOS = [
  {
    modo: "bookmarks",
    tituloKey: "ao3.actualizarBookmarks",
    subtituloKey: "ao3.actualizarBookmarksSubtitulo",
    infoKey: "ao3.actualizarBookmarksInfo",
  },
  {
    modo: "bookmarks-rapido",
    tituloKey: "ao3.actualizarBookmarksRapido",
    subtituloKey: "ao3.actualizarBookmarksRapidoSubtitulo",
    infoKey: "ao3.actualizarBookmarksRapidoInfo",
  },
  {
    modo: "marcados",
    tituloKey: "ao3.actualizarMarcados",
    subtituloKey: "ao3.actualizarMarcadosSubtitulo",
    infoKey: "ao3.actualizarMarcadosInfo",
  },
  {
    modo: "suscripciones",
    tituloKey: "ao3.actualizarSuscripciones",
    subtituloKey: "ao3.actualizarSuscripcionesSubtitulo",
    infoKey: "ao3.actualizarSuscripcionesInfo",
  },
  {
    modo: "wips",
    tituloKey: "ao3.actualizarWips",
    subtituloKey: "ao3.actualizarWipsSubtitulo",
    infoKey: "ao3.actualizarWipsInfo",
  },
];

export function Ao3() {
  const { t, i18n } = useTranslation();
  const logs = useFetch(() => api.importLog.list(20));
  const yo = useFetch(() => api.auth.yo(), [], "auth-yo");
  const [sincronizandoTodo, setSincronizandoTodo] = useState(false);
  const [avisoTodo, setAvisoTodo] = useState(false);

  async function sincronizarTodo() {
    setSincronizandoTodo(true);
    setAvisoTodo(false);
    try {
      await Promise.allSettled(MODOS.map(({ modo }) => api.sync.trigger(modo)));
      setAvisoTodo(true);
    } finally {
      setSincronizandoTodo(false);
    }
  }

  return (
    <div>
      <div className="arv-card">
        <h2 style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 2 }}>
          {t("ao3.titulo")}
          <InfoPopover>{t("ao3.info")}</InfoPopover>
        </h2>
        {yo.data && (
          <div className="arv-ao3-estado">
            <span className="arv-muted">
              {yo.data.ao3_username
                ? t("perfil.ao3ConectadoComo", { usuario: yo.data.ao3_username })
                : t("perfil.ao3SinConectar")}
            </span>
            <Link to="/ajustes">{t("ao3.configurar")}</Link>
          </div>
        )}
      </div>

      <button className="arv-btn" disabled={sincronizandoTodo} onClick={sincronizarTodo} style={{ marginBottom: 4 }}>
        {sincronizandoTodo ? t("ao3.sincronizandoTodo") : t("ao3.sincronizarTodo")}
      </button>
      {avisoTodo && <p className="arv-muted">{t("ao3.sincronizacionTodoEnCamino")}</p>}

      <div className="arv-lista-revista">
        {MODOS.map((props) => (
          <FilaSync key={props.modo} {...props} />
        ))}
      </div>

      {logs.loading && <Cargando />}
      {logs.error && <ErrorCarga error={logs.error} onReintentar={logs.reload} />}
      {logs.data?.length === 0 && <Vacio>{t("ao3.sinCorridas")}</Vacio>}

      {logs.data?.length > 0 && (
        <div className="arv-card">
          {logs.data?.map((log) => (
            <div className="arv-list-item" key={log.id} style={{ alignItems: "flex-start" }}>
              <div>
                <div style={{ fontWeight: 600 }}>{log.tipo}</div>
                <div className="arv-muted">{fechaCorta(log.fecha, i18n.language)}</div>
              </div>
              <div style={{ textAlign: "right" }} className="arv-muted">
                <div>
                  {t("ao3.nuevosYActualizados", { nuevos: log.fics_nuevos, actualizados: log.fics_actualizados })}
                </div>
                {log.errores > 0 && <div>{t("ao3.errores", { count: log.errores })}</div>}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function FilaSync({ modo, tituloKey, subtituloKey, infoKey }) {
  const { t } = useTranslation();
  const [estado, setEstado] = useState("idle"); // idle | disparando | disparado | error
  const [error, setError] = useState(null);

  async function disparar() {
    setEstado("disparando");
    setError(null);
    try {
      await api.sync.trigger(modo);
      setEstado("disparado");
    } catch (err) {
      setEstado("error");
      setError(err.message);
    }
  }

  return (
    <div className="arv-list-item" style={{ alignItems: "flex-start" }}>
      <div style={{ minWidth: 0 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
          <strong>{t(tituloKey)}</strong>
          <InfoPopover>{t(infoKey)}</InfoPopover>
        </div>
        <div className="arv-muted" style={{ fontSize: 12.5 }}>
          {error ?? (estado === "disparado" ? t("ao3.syncEnCamino") : t(subtituloKey))}
        </div>
      </div>
      <button
        type="button"
        className="arv-icon-btn"
        aria-label={t("ao3.actualizarAhora")}
        disabled={estado === "disparando"}
        onClick={disparar}
      >
        <RefreshCw size={16} className={estado === "disparando" ? "arv-icon-girando" : undefined} />
      </button>
    </div>
  );
}
