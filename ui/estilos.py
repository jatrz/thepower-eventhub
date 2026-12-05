"""Densidad visual de S12 y tema claro/oscuro, sin zoom global."""

CSS = """
:root {
  color-scheme: dark;
  --eh-fondo: #0b1220;
  --eh-superficie: #121a2b;
  --eh-superficie-2: #172235;
  --eh-superficie-3: #223044;
  --eh-input: #223044;
  --eh-linea: #334155;
  --eh-tinta: #e2e8f0;
  --eh-suave: #94a3b8;
  --eh-acento: #60a5fa;
  --eh-acento-fuerte: #2563eb;
  --eh-acento-tinta: #f8fbff;
  --eh-enlace: #60a5fa;
  --eh-boton: #2563eb;
  --eh-burbuja-usuario: #1e3a5f;
  --eh-burbuja-asistente: #172235;
  --eh-ok: #34d399;
  --eh-aviso: #f5b942;
  --eh-peligro: #f0a39a;
  --eh-investigar: #7c6cf0;
  --eh-investigar-fondo: rgba(124, 108, 240, 0.08);
  --eh-texto: 13px;
  --eh-control: 32px;
  --eh-espacio: 6px;
  --eh-ancho: min(1280px, calc(100% - 48px));
}
:root[data-theme="light"] {
  color-scheme: light;
  --eh-fondo: #e8edf4;
  --eh-superficie: #f4f6fa;
  --eh-superficie-2: #eef2f7;
  --eh-superficie-3: #e2e8f0;
  --eh-input: #e2e8f0;
  --eh-linea: #cbd5e1;
  --eh-tinta: #1e293b;
  --eh-suave: #475569;
  --eh-acento: #2563eb;
  --eh-acento-fuerte: #2563eb;
  --eh-acento-tinta: #ffffff;
  --eh-enlace: #1d4ed8;
  --eh-boton: #2563eb;
  --eh-burbuja-usuario: #dbeafe;
  --eh-burbuja-asistente: #f4f6fa;
  --eh-ok: #047857;
  --eh-aviso: #b45309;
  --eh-peligro: #b42318;
  --eh-investigar: #5b4cdb;
  --eh-investigar-fondo: rgba(91, 76, 219, 0.08);
}
* { box-sizing: border-box; }
html, body {
  width: 100% !important;
  max-width: 100% !important;
  margin: 0 !important;
  background: var(--eh-fondo) !important;
  color: var(--eh-tinta) !important;
  overflow-x: hidden !important;
}
html, body, .gradio-container {
  font-family: "Segoe UI", Inter, "Source Sans 3", sans-serif !important;
  font-size: var(--eh-texto) !important;
}
.gradio-container {
  width: var(--eh-ancho) !important;
  max-width: 1280px !important;
  --block-label-background-fill: var(--eh-superficie) !important;
  --block-label-text-color: var(--eh-suave) !important;
  --body-background-fill: var(--eh-fondo) !important;
  --body-text-color: var(--eh-tinta) !important;
  --body-text-color-subdued: var(--eh-suave) !important;
  --background-fill-primary: var(--eh-superficie) !important;
  --background-fill-secondary: var(--eh-burbuja-asistente) !important;
  --block-background-fill: var(--eh-superficie) !important;
  --input-background-fill: var(--eh-input) !important;
  --border-color-primary: var(--eh-linea) !important;
  --border-color-accent: var(--eh-linea) !important;
  --border-color-accent-subdued: var(--eh-linea) !important;
  --color-accent: var(--eh-boton, #2563eb) !important;
  --color-accent-soft: var(--eh-burbuja-usuario) !important;
  --color-text-link: var(--eh-enlace) !important;
  min-width: 0 !important;
  flex: 0 0 auto !important;
  align-self: center !important;
  margin-left: auto !important;
  margin-right: auto !important;
  padding: 6px 12px 8px !important;
  background: var(--eh-fondo) !important;
  color: var(--eh-tinta) !important;
  box-sizing: border-box !important;
}
.gradio-container .main,
.gradio-container .app,
.gradio-container .wrap,
.gradio-container .contain,
.gradio-container .tabs,
.gradio-container .tabitem,
.gradio-container .eh-cabecera,
.gradio-container .eh-cabecera-wrap,
.gradio-container .eh-chat-layout {
  width: 100% !important;
  max-width: 100% !important;
  min-width: 0 !important;
  margin-left: 0 !important;
  margin-right: 0 !important;
  box-sizing: border-box !important;
}
.gradio-container .main,
.gradio-container .app,
.gradio-container .eh-cabecera-wrap,
.gradio-container .eh-cabecera-wrap .html-container,
.gradio-container .eh-cabecera-wrap .prose {
  padding-left: 0 !important;
  padding-right: 0 !important;
}
.gradio-container .prose, .gradio-container .prose p, .gradio-container .md, .gradio-container p, .gradio-container li, .gradio-container span {
  color: var(--eh-tinta) !important;
  font-size: var(--eh-texto);
  line-height: 1.35;
}
.gradio-container label,
.gradio-container .label-wrap,
.gradio-container label > span,
.gradio-container .block-title,
.gradio-container .float,
.gradio-container span.float {
  color: var(--eh-suave) !important;
  background: var(--eh-superficie) !important;
  -webkit-text-fill-color: var(--eh-suave) !important;
  font-size: 12px !important;
  margin-bottom: 2px !important;
}
.gradio-container input,
.gradio-container textarea,
.gradio-container select,
.gradio-container option {
  color: var(--eh-tinta) !important;
  background: var(--eh-input) !important;
  border-color: var(--eh-linea) !important;
  font-size: 13px !important;
  min-height: var(--eh-control) !important;
}
.gradio-container input::placeholder,
.gradio-container textarea::placeholder {
  color: var(--eh-suave) !important;
  opacity: 1 !important;
}
.gradio-container input:disabled,
.gradio-container textarea:disabled,
.gradio-container select:disabled {
  color: var(--eh-suave) !important;
  background: var(--eh-superficie-3) !important;
  -webkit-text-fill-color: var(--eh-suave) !important;
  opacity: 1 !important;
}
.gradio-container input:focus,
.gradio-container textarea:focus,
.gradio-container select:focus {
  outline: 2px solid var(--eh-acento) !important;
  border-color: var(--eh-acento) !important;
}
.gradio-container button {
  min-height: var(--eh-control) !important;
  font-size: 13px !important;
  padding: 4px 10px !important;
  border-radius: 8px !important;
  color: var(--eh-tinta) !important;
  background: var(--eh-superficie-2) !important;
  border-color: var(--eh-linea) !important;
}
.gradio-container button:hover,
.gradio-container .wrap:hover {
  border-color: var(--eh-acento) !important;
}
.gradio-container button.primary,
.gradio-container button[class*="primary"] {
  background: var(--eh-acento-fuerte) !important;
  color: var(--eh-acento-tinta) !important;
  border-color: var(--eh-acento-fuerte) !important;
}
.gradio-container button[role="tab"] {
  min-height: 28px !important;
  padding: 3px 9px !important;
  font-size: 12px !important;
  background: transparent !important;
}
.gradio-container button[role="tab"][aria-selected="true"],
.gradio-container button.selected {
  color: var(--eh-tinta) !important;
  border-color: var(--eh-acento) !important;
}
.gradio-container .tabs { gap: 4px !important; }
.gradio-container .block,
.gradio-container .form,
.gradio-container .wrap,
.gradio-container .upload-container,
.gradio-container .image-container,
.gradio-container .audio-container,
.gradio-container .empty,
.gradio-container .file-preview,
.gradio-container table,
.gradio-container tr,
.gradio-container td,
.gradio-container th {
  background: var(--eh-superficie) !important;
  color: var(--eh-tinta) !important;
  border-color: var(--eh-linea) !important;
}
.gradio-container .block, .gradio-container .form {
  gap: var(--eh-espacio) !important;
  padding: 4px !important;
}
.gradio-container .eh-cabecera-wrap,
.gradio-container .eh-cabecera-wrap .html-container,
.gradio-container .eh-cabecera-wrap .prose {
  padding: 0 !important;
}
.gradio-container a { color: var(--eh-enlace) !important; }
.gradio-container .user,
.gradio-container .user-row,
.gradio-container .panel.user-row {
  background: var(--eh-burbuja-usuario) !important;
  background-color: var(--eh-burbuja-usuario) !important;
  color: var(--eh-tinta) !important;
  border-color: var(--eh-linea) !important;
  box-shadow: none !important;
}
.gradio-container .bot,
.gradio-container .bot-row {
  background: var(--eh-burbuja-asistente) !important;
  background-color: var(--eh-burbuja-asistente) !important;
  color: var(--eh-tinta) !important;
  border-color: var(--eh-linea) !important;
  box-shadow: none !important;
}
.gradio-container .bubble-wrap,
.gradio-container .message-wrap,
.gradio-container .pending {
  background: var(--eh-superficie) !important;
  color: var(--eh-tinta) !important;
}
.gradio-container .user :is(p, span, li, strong, em, div, h1, h2, h3, h4),
.gradio-container .bot :is(p, span, li, strong, em, div, h1, h2, h3, h4) {
  color: var(--eh-tinta) !important;
  background: transparent !important;
}
.gradio-container .user a,
.gradio-container .bot a {
  color: var(--eh-enlace) !important;
  background: transparent !important;
}
.gradio-container .user pre,
.gradio-container .bot pre,
.gradio-container .user code,
.gradio-container .bot code {
  color: var(--eh-tinta) !important;
  background: var(--eh-input) !important;
}
.gradio-container .message button,
.gradio-container .icon-button,
.gradio-container .audio-container,
.gradio-container .playback,
.gradio-container .controls,
.gradio-container .accordion,
.gradio-container details,
.gradio-container .progress-text,
.gradio-container .error {
  background: var(--eh-superficie) !important;
  color: var(--eh-tinta) !important;
  border-color: var(--eh-linea) !important;
}
.gradio-container .error { color: var(--eh-peligro) !important; }
.gradio-container {
  scrollbar-color: var(--eh-linea) var(--eh-superficie);
}
.gradio-container code,
.gradio-container pre,
.gradio-container .cm-editor,
.gradio-container .json-holder {
  color: var(--eh-tinta) !important;
  background: var(--eh-superficie-3) !important;
  font-size: 12px !important;
}
footer { display: none !important; }
.eh-cabecera {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 42px;
  margin: 0 0 4px;
  padding: 0 0 4px;
  border-bottom: 1px solid var(--eh-linea);
}
.eh-marca {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  background: var(--eh-acento);
  color: #f8fbff;
  font-size: 13px;
  font-weight: 700;
}
.eh-cabecera h1 { margin: 0; font-size: 15px; line-height: 1.1; letter-spacing: -0.03em; color: var(--eh-tinta); }
.eh-cabecera p { margin: 1px 0 0; color: var(--eh-suave); font-size: 12px; }
.eh-chips { margin-left: auto; display: flex; flex-wrap: wrap; gap: 4px; justify-content: flex-end; }
.eh-chips span {
  border: 1px solid var(--eh-linea);
  border-radius: 999px;
  padding: 1px 7px;
  color: var(--eh-suave);
  background: transparent !important;
  font-size: 11px;
}
.eh-controles { display: flex; align-items: center; }
.eh-tema {
  width: 32px !important;
  min-width: 32px !important;
  height: 32px !important;
  min-height: 32px !important;
  padding: 0 !important;
  display: inline-grid !important;
  place-items: center;
  border-radius: 8px !important;
  background: var(--eh-superficie-2) !important;
  color: var(--eh-tinta) !important;
  border: 1px solid var(--eh-linea) !important;
}
.eh-tema svg { width: 16px; height: 16px; stroke: var(--eh-tinta); fill: none; }
.eh-tema svg path { stroke: var(--eh-tinta); stroke-width: 1.8; }
.gradio-container .eh-audio button,
.gradio-container .eh-micro button {
  border-width: 1px !important;
  box-shadow: none !important;
  outline: none !important;
}
.eh-bienvenida {
  border: 1px solid var(--eh-linea);
  background: var(--eh-superficie);
  border-radius: 8px;
  padding: 6px 8px;
  margin-bottom: 4px;
}
.eh-bienvenida strong { font-size: 13px; color: var(--eh-tinta); }
.eh-bienvenida p { margin: 2px 0 0; color: var(--eh-suave); font-size: 12px; }
.eh-chat-layout { align-items: stretch !important; gap: 8px !important; }
.eh-chat { min-height: 240px; }
.eh-chat-layout > .eh-lado { align-self: flex-start !important; }
.gradio-container .eh-chat-restaurar {
  position: absolute;
  top: 4px;
  right: 40px;
  z-index: 21;
  width: 24px;
  height: 24px;
  min-height: 24px !important;
  padding: 3px !important;
}
.eh-chat-restaurar svg {
  width: 16px;
  height: 16px;
  stroke: var(--eh-suave);
  fill: none;
}
.eh-chat-restaurar:focus-visible { outline: 2px solid var(--eh-acento); }
.eh-lado { min-width: 0; }
.eh-nota, .eh-vacio p { color: var(--eh-suave); font-size: 12px; margin: 2px 0; }
.eh-vacio {
  border: 1px dashed var(--eh-linea);
  border-radius: 8px;
  padding: 8px;
  background: var(--eh-superficie);
}
.eh-metricas, .eh-panel { display: flex; flex-wrap: wrap; gap: 6px; }
.eh-metrica, .eh-panel article {
  background: var(--eh-superficie-2);
  border: 1px solid var(--eh-linea);
  border-radius: 8px;
  padding: 5px 7px;
  min-width: 96px;
}
.eh-metrica strong { display: block; font-size: 14px; line-height: 1.1; color: var(--eh-tinta); }
.eh-metrica span { color: var(--eh-suave); font-size: 11px; background: transparent !important; }
.eh-barra { display: grid; grid-template-columns: 128px 1fr 52px; gap: 6px; align-items: center; margin: 3px 0; }
.eh-barra b { display: block; height: 7px; background: var(--eh-superficie-3); border-radius: 999px; overflow: hidden; }
.eh-barra i { display: block; height: 100%; background: var(--eh-acento); }
.eh-barra em { font-style: normal; color: var(--eh-suave); font-size: 11px; }
.eh-diagrama { max-height: 420px; overflow: auto; border: 1px solid var(--eh-linea); border-radius: 8px; background: var(--eh-fondo); }
.eh-diagrama svg { width: 100%; max-height: 400px; height: auto; }
.eh-aviso { color: var(--eh-aviso); font-size: 12px; }
.eh-ok { color: var(--eh-ok); }
.eh-error { color: var(--eh-peligro); }
.eh-imagen, .eh-audio, .eh-micro { min-height: 0 !important; overflow: visible !important; max-height: none !important; }
.eh-audio audio, .eh-audio .audio-container { max-height: none !important; overflow: visible !important; }
.eh-lado { max-height: none !important; overflow: visible !important; }
.eh-lado .prose { margin: 0; }
.eh-chat { height: auto !important; max-height: none !important; overflow: visible !important; }
.eh-chat .bubble-wrap {
  min-height: 230px;
  max-height: min(480px, 52vh) !important;
  resize: vertical;
  overflow: auto !important;
}
/* El navegador escribe la altura elegida en el estilo del area redimensionable. */
.eh-chat .bubble-wrap[style*="height"] { max-height: none !important; }
.eh-chat .bubble-wrap::-webkit-resizer {
  background: repeating-linear-gradient(
    135deg, transparent 0 3px, var(--eh-suave) 3px 5px
  );
  border: 3px solid var(--eh-superficie);
}
html, body {
  height: auto !important;
  min-height: 100% !important;
  overflow-x: hidden !important;
  overflow-y: auto !important;
}
gradio-app,
.gradio-container,
.gradio-container .main,
.gradio-container .app,
.gradio-container .contain,
.gradio-container .tabs,
.gradio-container .tabitem,
.gradio-container [role="tabpanel"] {
  height: auto !important;
  max-height: none !important;
  overflow: visible !important;
}
@media (max-width: 720px) {
  :root { --eh-ancho: calc(100% - 16px); }
  .eh-chips { display: none; }
}
"""

CABECERA = """
<div class="eh-cabecera">
  <div class="eh-marca" aria-hidden="true">E</div>
  <div>
    <h1>EventHub — Multimodal &amp; Deep Research</h1>
    <p>Asistente local de eventos, visión, voz e investigación.</p>
  </div>
  <div class="eh-chips" aria-label="Tecnologías utilizadas">
    <span>Gemini</span><span>LangGraph</span><span>PostgreSQL</span><span>Tavily</span><span>Cloud TTS</span>
  </div>
  <div class="eh-controles" id="eh-controles"></div>
</div>
"""

HEAD_TEMA = """
<style>
html {
  color-scheme: dark;
  --eh-fondo: #0b1220;
  --eh-superficie: #121a2b;
  --eh-superficie-2: #172235;
  --eh-input: #223044;
  --eh-linea: #334155;
  --eh-tinta: #e2e8f0;
  --eh-suave: #94a3b8;
  --eh-enlace: #60a5fa;
  --eh-boton: #2563eb;
  --eh-burbuja-usuario: #1e3a5f;
  --eh-burbuja-asistente: #172235;
  --eh-peligro: #f0a39a;
}
html[data-theme="light"] {
  color-scheme: light;
  --eh-fondo: #e8edf4;
  --eh-superficie: #f4f6fa;
  --eh-superficie-2: #eef2f7;
  --eh-input: #e2e8f0;
  --eh-linea: #cbd5e1;
  --eh-tinta: #1e293b;
  --eh-suave: #475569;
  --eh-enlace: #1d4ed8;
  --eh-boton: #2563eb;
  --eh-burbuja-usuario: #dbeafe;
  --eh-burbuja-asistente: #f4f6fa;
  --eh-peligro: #b42318;
}
html, body, gradio-app {
  background: var(--eh-fondo) !important;
  color: var(--eh-tinta) !important;
}
.gradio-container {
  width: min(1280px, calc(100% - 48px)) !important;
  max-width: 1280px !important;
  margin-left: auto !important;
  margin-right: auto !important;
  background: var(--eh-fondo) !important;
  color: var(--eh-tinta) !important;
  --body-background-fill: var(--eh-fondo) !important;
  --body-text-color: var(--eh-tinta) !important;
  --body-text-color-subdued: var(--eh-suave) !important;
  --background-fill-primary: var(--eh-superficie) !important;
  --background-fill-secondary: var(--eh-burbuja-asistente) !important;
  --block-background-fill: var(--eh-superficie) !important;
  --block-label-background-fill: var(--eh-superficie) !important;
  --block-label-text-color: var(--eh-suave) !important;
  --block-title-text-color: var(--eh-tinta) !important;
  --input-background-fill: var(--eh-input) !important;
  --input-text-color: var(--eh-tinta) !important;
  --border-color-primary: var(--eh-linea) !important;
  --border-color-accent: var(--eh-linea) !important;
  --border-color-accent-subdued: var(--eh-linea) !important;
  --color-accent-soft: var(--eh-burbuja-usuario) !important;
  --color-text-link: var(--eh-enlace) !important;
  --color-text-secondary: var(--eh-suave) !important;
  --button-primary-background-fill: var(--eh-boton) !important;
  --button-primary-text-color: #f8fbff !important;
  --button-secondary-background-fill: var(--eh-superficie-2) !important;
  --button-secondary-text-color: var(--eh-tinta) !important;
}
.gradio-container label {
  color: var(--eh-suave) !important;
  background: var(--eh-superficie) !important;
  -webkit-text-fill-color: var(--eh-suave) !important;
}
.gradio-container .user,
.gradio-container .user-row {
  background: var(--eh-burbuja-usuario) !important;
  background-color: var(--eh-burbuja-usuario) !important;
  color: var(--eh-tinta) !important;
}
.gradio-container .bot,
.gradio-container .bot-row {
  background: var(--eh-burbuja-asistente) !important;
  background-color: var(--eh-burbuja-asistente) !important;
  color: var(--eh-tinta) !important;
}
.gradio-container .user :is(p, span, li, strong, em),
.gradio-container .bot :is(p, span, li, strong, em) {
  color: var(--eh-tinta) !important;
  background: transparent !important;
}
html, body, gradio-app, .gradio-container, .gradio-container [role="tabpanel"] {
  height: auto !important;
  max-height: none !important;
  overflow-x: hidden !important;
  overflow-y: visible !important;
}
html, body { overflow-y: auto !important; }
</style>
<script>
(function () {
  var CLAVE = "eventhub-s12-theme";
  try {
    var guardado = localStorage.getItem(CLAVE);
    document.documentElement.dataset.theme = guardado === "light" ? "light" : "dark";
  } catch (error) {}
  var SOL = ["M12 8.2A3.8 3.8 0 1 0 12 15.8 3.8 3.8 0 0 0 12 8.2z", "M12 3.5v1.8", "M12 18.7v1.8", "M3.5 12h1.8", "M18.7 12h1.8", "M6 6l1.3 1.3", "M16.7 16.7l1.3 1.3", "M18 6l-1.3 1.3", "M7.3 16.7l-1.3 1.3"];
  var LUNA = ["M16.5 14.2A6.2 6.2 0 0 1 9.8 6.2 6.4 6.4 0 1 0 16.5 14.2z"];
  function icono(trazos) {
    var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    trazos.forEach(function (d) {
      var path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute("d", d);
      path.setAttribute("stroke-width", "1.7");
      path.setAttribute("stroke-linecap", "round");
      path.setAttribute("stroke-linejoin", "round");
      svg.appendChild(path);
    });
    return svg;
  }
  function sincronizar(boton) {
    var claro = document.documentElement.dataset.theme === "light";
    boton.replaceChildren(icono(claro ? LUNA : SOL));
    boton.setAttribute("aria-label", claro ? "Cambiar a modo oscuro" : "Cambiar a modo claro");
    boton.setAttribute("aria-pressed", claro ? "false" : "true");
  }
  function colocar() {
    var chat = document.querySelector(".eh-chat");
    if (chat && !chat.querySelector(".eh-chat-restaurar")) {
      var restaurar = document.createElement("button");
      restaurar.type = "button";
      restaurar.className = "eh-chat-restaurar";
      restaurar.setAttribute("aria-label", "Restaurar altura de conversación");
      restaurar.title = "Restaurar altura de conversación";
      restaurar.appendChild(icono(["M4 10a8 8 0 1 1 1 8", "M4 4v6h6"]));
      chat.appendChild(restaurar);
    }
    var hueco = document.getElementById("eh-controles");
    if (!hueco) return;
    var boton = document.getElementById("eh-tema");
    if (boton && hueco.contains(boton)) return;
    if (!boton) {
      boton = document.createElement("button");
      boton.type = "button";
      boton.id = "eh-tema";
      boton.className = "eh-tema";
    }
    hueco.appendChild(boton);
    sincronizar(boton);
  }
  document.addEventListener("click", function (evento) {
    var restaurar = evento.target.closest && evento.target.closest(".eh-chat-restaurar");
    if (restaurar) {
      evento.preventDefault();
      evento.stopPropagation();
      restaurar.closest(".eh-chat").querySelector(".bubble-wrap").style.removeProperty("height");
      return;
    }
    var boton = evento.target.closest && evento.target.closest("#eh-tema");
    if (!boton) return;
    evento.preventDefault();
    evento.stopPropagation();
    var siguiente = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = siguiente;
    try { localStorage.setItem(CLAVE, siguiente); } catch (error) {}
    sincronizar(boton);
  }, true);
  colocar();
  document.addEventListener("DOMContentLoaded", colocar);
  new MutationObserver(colocar).observe(document.documentElement, { childList: true, subtree: true });
})();
</script>
"""
