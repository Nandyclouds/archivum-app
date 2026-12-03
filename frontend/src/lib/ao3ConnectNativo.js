// Puente al plugin nativo de Android (ver mobile/android/.../Ao3ConnectPlugin.java)
// — no existe en la web/PWA: `window.Capacitor` solo lo inyecta el WebView de
// la app nativa, así que estas funciones son no-ops seguros fuera de ahí.
export function hayConexionAo3Nativa() {
  return Boolean(window.Capacitor?.isNativePlatform?.() && window.Capacitor?.Plugins?.Ao3Connect);
}

export async function conectarAo3Nativo() {
  const { cookie } = await window.Capacitor.Plugins.Ao3Connect.conectar();
  return cookie;
}
