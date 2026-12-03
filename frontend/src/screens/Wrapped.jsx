import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { X, Languages } from "lucide-react";
import { useFetch } from "../lib/useFetch";
import { api } from "../lib/api";
import { Cargando, ErrorCarga } from "../components/EstadoCarga";
import i18n, { cambiarIdioma } from "../i18n";

// Paleta de fondos para las tarjetas "de paso" (todas menos la de cierre):
// colores oscuros y saturados a propósito, bien distintos de la paleta
// cream/terracota del resto de la app — el Wrapped es una experiencia
// aparte, more "evento especial" que "pantalla más de Archivum".
const PALETAS = [
  { bg: "#2a1f3d", fg: "#f3e8ff", accent: "#e6b8ff" },
  { bg: "#1f2e3d", fg: "#e8f4ff", accent: "#8fd3ff" },
  { bg: "#3d1f28", fg: "#ffece6", accent: "#ff9d7a" },
  { bg: "#1f3d2e", fg: "#e8fff0", accent: "#9dffb0" },
  { bg: "#3d321f", fg: "#fff5e0", accent: "#ffd27a" },
];

function paleta(i) {
  return PALETAS[i % PALETAS.length];
}

function numero(n) {
  // es-419 = español latinoamericano "neutro" (código IETF para justamente
  // evitar convenciones de un país puntual en el formato de número).
  return Number(n ?? 0).toLocaleString(i18n.language === "en" ? "en-US" : "es-419");
}

// Para que la frase de cada tarjeta no sea siempre la misma línea fija:
// según dónde cae `valor` respecto a los dos umbrales, devuelve el sufijo
// de la clave de traducción correspondiente ("Bajo"/""/"Alto") — ver los
// *Joke/*JokeBajo/*JokeAlto en es.json/en.json.
function tramo(valor, umbralBajo, umbralAlto) {
  if (valor < umbralBajo) return "Bajo";
  if (valor >= umbralAlto) return "Alto";
  return "";
}

export function Wrapped() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [anio, setAnio] = useState(null); // null = todos los tiempos

  const datos = useFetch(() => api.stats.wrapped(anio), [anio], `wrapped:${anio ?? "todos"}`);

  return (
    <div className="arv-wrapped">
      <div className="arv-wrapped-controles">
        <button className="arv-wrapped-icon-btn" onClick={() => navigate("/")} aria-label={t("wrapped.cerrar")}>
          <X size={20} />
        </button>
        <div className="arv-wrapped-selector-anio">
          <button className={anio === null ? "active" : ""} onClick={() => setAnio(null)}>
            {t("wrapped.todosLosTiempos")}
          </button>
          {(datos.data?.anios_disponibles ?? []).map((a) => (
            <button key={a} className={anio === a ? "active" : ""} onClick={() => setAnio(a)}>
              {a}
            </button>
          ))}
        </div>
        <button
          className="arv-wrapped-icon-btn"
          onClick={() => cambiarIdioma(i18n.language === "es" ? "en" : "es")}
          aria-label={t("wrapped.cambiarIdioma")}
        >
          <Languages size={20} />
        </button>
      </div>

      <div className="arv-wrapped-contenido">
        {datos.loading && (
          <div style={{ padding: 20 }}>
            <Cargando />
          </div>
        )}
        {datos.error && (
          <div style={{ padding: 20 }}>
            <ErrorCarga error={datos.error} onReintentar={datos.reload} />
          </div>
        )}
        {datos.data && <Tarjetas datos={datos.data} anio={anio} />}
      </div>
    </div>
  );
}

function Tarjeta({ index, children, className = "" }) {
  const { bg, fg } = paleta(index);
  return (
    <section className={`arv-wrapped-tarjeta ${className}`} style={{ background: bg, color: fg }}>
      {children}
    </section>
  );
}

function Kicker({ children, index }) {
  const { accent } = paleta(index);
  return (
    <p className="arv-wrapped-kicker" style={{ color: accent }}>
      {children}
    </p>
  );
}

function ListaTop({ items, index }) {
  const { accent } = paleta(index);
  return (
    <ol className="arv-wrapped-lista">
      {items.map((item, i) => (
        <li key={item.nombre}>
          <span className="arv-wrapped-lista-num" style={{ color: accent }}>
            {i + 1}
          </span>
          {item.nombre}
        </li>
      ))}
    </ol>
  );
}

function Tarjetas({ datos, anio }) {
  const { t } = useTranslation();
  let i = -1;
  const next = () => ++i;

  return (
    <>
      <Tarjeta index={next()}>
        <h1 className="arv-wrapped-titulo-grande">
          {anio ? t("wrapped.portadaTituloAnio", { anio }) : t("wrapped.portadaTituloTodos")}
        </h1>
      </Tarjeta>

      <Tarjeta index={next()}>
        <Kicker index={i}>{t("wrapped.ficsTitulo")}</Kicker>
        <p className="arv-wrapped-numero-gigante">{numero(datos.total_fics_leidos)}</p>
        <p className="arv-wrapped-texto">
          {datos.total_fics_leidos > 0
            ? t("wrapped.ficsJoke" + tramo(datos.total_fics_leidos, 30, 151))
            : t("wrapped.ficsJokeCero")}
        </p>
      </Tarjeta>

      <Tarjeta index={next()}>
        <Kicker index={i}>{t("wrapped.palabrasTitulo")}</Kicker>
        <p className="arv-wrapped-numero-gigante">{numero(datos.total_palabras_leidas)}</p>
        <p className="arv-wrapped-texto">
          {t("wrapped.palabrasJoke" + tramo(datos.total_palabras_leidas, 300000, 2000000))}
        </p>
        {datos.total_palabras_leidas > 0 && (
          <p className="arv-wrapped-dato-chico">
            {t("wrapped.horasLeyendo", { horas: numero(datos.horas_leyendo_aprox) })}
            <br />
            {t("wrapped.comparacionAnillos", { veces: numero(datos.veces_senor_de_los_anillos) })}
          </p>
        )}
      </Tarjeta>

      {datos.top_fandoms.length > 0 && (
        <Tarjeta index={next()}>
          <Kicker index={i}>{t("wrapped.fandomTitulo")}</Kicker>
          <ListaTop items={datos.top_fandoms} index={i} />
          <p className="arv-wrapped-texto">
            {t(
              "wrapped.fandomJoke" +
                tramo(datos.top_fandoms[0].total / Math.max(datos.total_fics_leidos, 1), 0.15, 0.4)
            )}
          </p>
        </Tarjeta>
      )}

      {datos.top_ships_romanticos.length > 0 && (
        <Tarjeta index={next()}>
          <Kicker index={i}>{t("wrapped.shipTitulo")}</Kicker>
          <ListaTop items={datos.top_ships_romanticos} index={i} />
          <p className="arv-wrapped-texto">
            {t(
              "wrapped.shipJoke" +
                tramo(datos.top_ships_romanticos[0].total / Math.max(datos.total_fics_leidos, 1), 0.1, 0.35)
            )}
          </p>
        </Tarjeta>
      )}

      {datos.top_ships_amistad.length > 0 && (
        <Tarjeta index={next()}>
          <Kicker index={i}>{t("wrapped.amistadTitulo")}</Kicker>
          <ListaTop items={datos.top_ships_amistad} index={i} />
          <p className="arv-wrapped-texto">
            {t(
              "wrapped.amistadJoke" +
                tramo(datos.top_ships_amistad[0].total / Math.max(datos.total_fics_leidos, 1), 0.05, 0.2)
            )}
          </p>
        </Tarjeta>
      )}

      {datos.top_tags.length > 0 && (
        <Tarjeta index={next()}>
          <Kicker index={i}>{t("wrapped.tagsTitulo")}</Kicker>
          <ListaTop items={datos.top_tags} index={i} />
          <p className="arv-wrapped-texto">
            {t(
              "wrapped.tagsJoke" +
                tramo(datos.top_tags[0].total / Math.max(datos.total_fics_leidos, 1), 0.1, 0.3)
            )}
          </p>
        </Tarjeta>
      )}

      {datos.autor_favorito && (
        <Tarjeta index={next()}>
          <Kicker index={i}>{t("wrapped.autorTitulo")}</Kicker>
          <p className="arv-wrapped-numero-gigante arv-wrapped-numero-chico">{datos.autor_favorito.nombre}</p>
          <p className="arv-wrapped-texto">{t("wrapped.autorJoke" + tramo(datos.autor_favorito.total, 3, 10))}</p>
        </Tarjeta>
      )}

      {datos.fic_mas_largo && (
        <Tarjeta index={next()}>
          <Kicker index={i}>{t("wrapped.largoTitulo")}</Kicker>
          <p className="arv-wrapped-numero-gigante arv-wrapped-numero-chico">{datos.fic_mas_largo.titulo}</p>
          <p className="arv-wrapped-texto">
            {t("wrapped.largoPalabras", { palabras: numero(datos.fic_mas_largo.word_count) })}
          </p>
          <p className="arv-wrapped-texto">
            {t("wrapped.largoJoke" + tramo(datos.fic_mas_largo.word_count, 20000, 150000))}
          </p>
        </Tarjeta>
      )}

      {(datos.total_veces_lloro > 0 || datos.fic_mas_releido) && (
        <Tarjeta index={next()}>
          {datos.total_veces_lloro > 0 && (
            <>
              <Kicker index={i}>{t("wrapped.lloroTitulo")}</Kicker>
              <p className="arv-wrapped-numero-gigante">{numero(datos.total_veces_lloro)}</p>
              <p className="arv-wrapped-texto">
                {t("wrapped.lloroJoke" + tramo(datos.total_veces_lloro, 3, 10))}
              </p>
            </>
          )}
          {datos.fic_mas_releido && (
            <div style={{ marginTop: datos.total_veces_lloro > 0 ? 28 : 0 }}>
              <Kicker index={i}>{t("wrapped.releidoTitulo")}</Kicker>
              <p className="arv-wrapped-numero-gigante arv-wrapped-numero-chico">{datos.fic_mas_releido.titulo}</p>
              <p className="arv-wrapped-texto">
                {t("wrapped.releidoVeces", { count: datos.fic_mas_releido.relecturas })}
              </p>
            </div>
          )}
        </Tarjeta>
      )}

      {datos.resena_al_azar && (
        <Tarjeta index={next()}>
          <Kicker index={i}>{t("wrapped.resenaTitulo")}</Kicker>
          <p className="arv-wrapped-cita">“{datos.resena_al_azar.texto}”</p>
          <p className="arv-wrapped-dato-chico">
            {t("wrapped.resenaDe", { titulo: datos.resena_al_azar.titulo, autor: datos.resena_al_azar.autor })}
          </p>
          <p className="arv-wrapped-texto">
            {t("wrapped.resenaJoke" + tramo(datos.resena_al_azar.rating, 3, 5))}
          </p>
        </Tarjeta>
      )}

      <TarjetaFinal datos={datos} anio={anio} />
    </>
  );
}

function TarjetaFinal({ datos, anio }) {
  const { t } = useTranslation();
  const ships = datos.top_ships_romanticos.length > 0 ? datos.top_ships_romanticos : datos.top_ships_amistad;

  return (
    <section className="arv-wrapped-tarjeta-final">
      <div className="arv-wrapped-final-swirl" />
      <div className="arv-wrapped-final-cuerpo">
        <h2 className="arv-wrapped-final-titulo">
          {anio ? t("wrapped.portadaTituloAnio", { anio }) : t("wrapped.portadaTituloTodos")}
        </h2>

        <div className="arv-wrapped-final-columnas">
          <div>
            <p className="arv-wrapped-final-etiqueta">{t("wrapped.finalTopFandoms")}</p>
            {datos.top_fandoms.length > 0 ? (
              <ListaTop items={datos.top_fandoms} index={0} />
            ) : (
              <p className="arv-wrapped-dato-chico">{t("wrapped.sinDatos")}</p>
            )}
          </div>
          <div>
            <p className="arv-wrapped-final-etiqueta">{t("wrapped.finalTopShips")}</p>
            {ships.length > 0 ? (
              <ListaTop items={ships} index={0} />
            ) : (
              <p className="arv-wrapped-dato-chico">{t("wrapped.sinDatos")}</p>
            )}
          </div>
        </div>

        <div className="arv-wrapped-final-columnas">
          <div>
            <p className="arv-wrapped-final-etiqueta">{t("wrapped.finalPalabras")}</p>
            <p className="arv-wrapped-final-numero">{numero(datos.total_palabras_leidas)}</p>
          </div>
          <div>
            <p className="arv-wrapped-final-etiqueta">{t("wrapped.finalFics")}</p>
            <p className="arv-wrapped-final-numero">{numero(datos.total_fics_leidos)}</p>
          </div>
        </div>

        <div className="arv-wrapped-final-pie">
          <span className="arv-wrapped-final-marca">Archivum</span>
          <span>{t("wrapped.finalPie")}</span>
        </div>
      </div>
    </section>
  );
}
