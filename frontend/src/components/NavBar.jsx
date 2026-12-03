import { NavLink } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useNovedades } from "../lib/NovedadesContext";
import navPerfil from "../assets/ilustraciones/nav_perfil.png";
import navPanel from "../assets/ilustraciones/nav_panel.png";
import navBuscar from "../assets/ilustraciones/nav_buscar.png";
import navColecciones from "../assets/ilustraciones/nav_colecciones.png";
import navRecomendar from "../assets/ilustraciones/nav_recomendar.png";
import navNovedades from "../assets/ilustraciones/nav_novedades.png";
import navAo3 from "../assets/ilustraciones/nav_ao3.png";
import navArchivo from "../assets/ilustraciones/nav_archivo.png";

const TABS = [
  { to: "/", key: "perfil", icon: navPerfil, end: true },
  { to: "/panel", key: "panel", icon: navPanel },
  { to: "/buscar", key: "buscar", icon: navBuscar },
  { to: "/colecciones", key: "colecciones", icon: navColecciones },
  { to: "/recomendar", key: "recomendar", icon: navRecomendar },
  { to: "/novedades", key: "novedades", icon: navNovedades },
  { to: "/ao3", key: "ao3", icon: navAo3 },
  { to: "/archivo", key: "archivo", icon: navArchivo },
];

export function NavBar({ className = "", minimal = false }) {
  const { t } = useTranslation();
  const { lista } = useNovedades();
  const noLeidas = lista.length;
  // En Perfil la barra de abajo solo muestra volver a Perfil (ya estás acá,
  // pero sirve de referencia) y saltar al Panel, desde donde se accede al
  // resto de las pestañas con la barra normal de arriba.
  const tabs = minimal ? TABS.filter((tab) => tab.key === "perfil" || tab.key === "panel") : TABS;

  return (
    <nav
      className={`arv-scrollnav${minimal ? " arv-scrollnav-minimal" : ""}${className ? ` ${className}` : ""}`}
    >
      {tabs.map(({ to, key, icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          className={({ isActive }) => `arv-tab${isActive ? " active" : ""}`}
          aria-label={minimal ? t(`nav.${key}`) : undefined}
        >
          <span
            className={`arv-tab-icon${minimal ? " arv-tab-icon-grande" : ""}`}
            style={{ "--arv-tab-icon-img": `url(${icon})` }}
          />
          {!minimal && <span>{t(`nav.${key}`)}</span>}
          {key === "novedades" && noLeidas > 0 && <span className="arv-tab-badge">{noLeidas}</span>}
        </NavLink>
      ))}
    </nav>
  );
}
