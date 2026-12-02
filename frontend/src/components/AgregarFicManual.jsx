import { useState } from "react";
import { useTranslation } from "react-i18next";
import { api } from "../lib/api";
import { InfoPopover } from "./InfoPopover";
import {
  CamposFicManual,
  valoresInicialesFicManual,
  payloadDesdeValoresFicManual,
} from "./CamposFicManual";

export function AgregarFicManual({ onAgregado }) {
  const { t } = useTranslation();
  const [abierto, setAbierto] = useState(false);
  const [valores, setValores] = useState(() => valoresInicialesFicManual());
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState(null);

  async function guardar() {
    if (!valores.titulo.trim()) {
      setError(t("ficManual.tituloRequerido"));
      return;
    }
    setGuardando(true);
    setError(null);
    try {
      await api.fics.crearManual(payloadDesdeValoresFicManual(valores));
      setValores(valoresInicialesFicManual());
      setAbierto(false);
      onAgregado?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setGuardando(false);
    }
  }

  if (!abierto) {
    return (
      <button
        type="button"
        className="arv-btn arv-btn-secondary arv-btn-compacto"
        onClick={() => setAbierto(true)}
      >
        {t("ficManual.abrir")}
      </button>
    );
  }

  return (
    <div className="arv-card">
      <h3 style={{ display: "flex", alignItems: "center", gap: 6 }}>
        {t("ficManual.tituloCard")}
        <InfoPopover>{t("ficManual.info")}</InfoPopover>
      </h3>
      <CamposFicManual valores={valores} set={setValores} />
      <div style={{ display: "flex", gap: 8, marginTop: 10 }}>
        <button className="arv-btn" disabled={guardando} onClick={guardar}>
          {guardando ? t("ficManual.guardando") : t("ficManual.guardar")}
        </button>
        <button
          type="button"
          className="arv-btn arv-btn-secondary arv-btn-compacto"
          disabled={guardando}
          onClick={() => {
            setAbierto(false);
            setError(null);
            setValores(valoresInicialesFicManual());
          }}
        >
          {t("ficManual.cancelar")}
        </button>
      </div>
      {error && <p style={{ color: "var(--color-accent)" }}>{error}</p>}
    </div>
  );
}
