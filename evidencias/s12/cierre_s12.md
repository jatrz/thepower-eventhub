# Cierre técnico S12 — EventHub Multimodal & Deep Research

Fecha de cierre: 5 de diciembre de 2026. La captura 05 definitiva fue sustituida y revisada visualmente por el usuario. **Solo queda pendiente la revalidación visual exhaustiva en ambos temas y resoluciones**, no la recuperación de la investigación ni las regresiones offline.

## 1. Correcciones

- Instrumentación: la ejecución de cualquier nodo interno identifica al padre `investigar`; no aparece como omitido. La ruta incluye los internos sin crear una medición ficticia del padre.
- Latencias: se suman ejecuciones repetidas de un nodo y se separan suma de nodos, pared del turno, pared de búsquedas paralelas y suma individual de búsquedas.
- Checkpoints antiguos: se corrige exclusivamente su presentación. No se reescriben sus trazas. Los contadores reales se mantienen.
- Nuevos turnos: el tiempo de pared se mide desde `preparar_entrada` hasta el final del último nodo y se guarda en el checkpoint, en lugar de quedar solo en el resultado exterior de `invoke`.
- Diagrama: Mermaid viene del grafo compilado con `xray=True`. SVG y PNG comparten geometría, flechas y decisiones discontinuas; los saltos no atraviesan cajas intermedias. Herramientas vuelve a chatbot y no hay una arista herramientas–consolidar.
- Temporalidad: fecha actual explícita y clasificación local de las fechas devueltas por el catálogo. No se presenta stock estático como confirmación de venta actual ni un evento pasado como próximo.
- Seguridad de archivos: Gradio ya no autoriza toda la raíz del proyecto; solo evidencias S12 y audios de salida.
- Validación offline reproducible: `pytest --offline` bloquea red externa, permite loopback y omite explícitamente las integraciones remotas.

No se cambió el flujo funcional del agente, el catálogo, los pedidos, las paletas ni la lógica del redimensionamiento.

## 2. Archivos de este cierre

Modificados:

- [entrada.py](../../graphs/s12/entrada.py), [estado.py](../../graphs/s12/estado.py), [grafo.py](../../graphs/s12/grafo.py), [prompt.py](../../graphs/s12/prompt.py).
- [app.py](../../ui/app.py), [formato.py](../../ui/formato.py), [diagrama.py](../../ui/diagrama.py).
- [test_s12.py](../../tests/test_s12.py), [test_s12_ui.py](../../tests/test_s12_ui.py), [.gitignore](../../.gitignore) y [README](../../README.md).
- Se regeneraron [diagrams/s12_graph.mmd](../../diagrams/s12_graph.mmd), [grafo.mmd](grafo.mmd), [grafo.svg](grafo.svg) y [grafo.png](grafo.png).

Nuevos:

- [tests/conftest.py](../../tests/conftest.py), modo offline explícito.
- [demostracion_final_recuperada.json](demostracion_final_recuperada.json), [informe_demostracion_final_recuperada.md](informe_demostracion_final_recuperada.md).
- [inventario_cierre.json](inventario_cierre.json), este informe y copias preservadas en [historico/](historico/).

Los cambios históricos que ya existían en V2/V3 y observabilidad se revisaron: separan la carga explícita de `.env2`; no se modificaron durante este cierre. Las reubicaciones anteriores de evidencias S5/S6 se conservaron y sus referencias documentales se actualizaron.

## 3. Requisitos

La [tabla de trazabilidad del README](../../README.md#trazabilidad-de-requisitos-de-s12) relaciona texto/imagen/audio, evidencia estructurada, memoria, herramientas, investigación, límites, errores, privacidad, TTS, temporalidad, instrumentación, diagrama e interfaz con su implementación y validación.

La revalidación visual exhaustiva en ambos temas a las dos resoluciones no se considera completada por la automatización de este cierre.

## 4. Investigación exacta recuperada

`s12-1447790c-239d-4544-a2ff-d831921391b5`, turno 1:

- Consulta del FIB de Benicàssim en 2027, transporte público desde Valencia, alojamiento, presupuesto y clima/equipaje.
- 4 subpreguntas, 4/5 búsquedas, 20 resultados y 7 fuentes citadas.
- Gemini 3, Tavily 4, TTS 0; sin errores.
- Nodos redondeados: preparar 0,00; chatbot 1,10; planificar 1,18; buscar 1,79; validar 0,00; sintetizar 2,75; consolidar 0,00 s.
- Suma de nodos medidos: 6,81 s. Búsquedas: 1,79 s de pared y 4,94 s de suma individual.
- **6,93 s de pared total:** valor original redondeado visible en la captura manual 04. No se guardó en el checkpoint y no se reconstruyó ni introdujo a mano en la interfaz.

La captura 05 definitiva muestra `investigar` en la ruta, y solo herramientas/sintetizar_voz como omitidos. La pared histórica aparece como no disponible. No se confundió esta ejecución con las validaciones anteriores.

320–500 EUR por persona es una estimación general, no una cotización de 2027. No se verificaron sus disponibilidades, precios concretos ni meteorología futura. El estado técnico `completa` no garantiza todas las afirmaciones; las fuentes difieren en autoridad y actualidad.

## 5. Inventario de evidencias

| Material | Estado y procedencia |
|---|---|
| [Captura 01](capturas/01_entrada_multimodal_y_memoria.png) | PNG real, íntegro, legible, sin modificación; tres turnos del hilo multimodal original |
| [Captura 02](capturas/02_memoria_postgresql.png) | PNG original intacto; recuperación manual tras reinicio del PC |
| [Captura 03](capturas/03_audio_stt_tts.png) | PNG original intacto; STT/TTS y reproducción comprobada por el usuario; contiene la imprecisión temporal histórica |
| [Captura 04, chat](capturas/04_deep_research-chat.png) | PNG original intacto de la última investigación |
| [Captura 04, informe](capturas/04_deep_research-informe.png) | PNG original intacto; acredita el dato original de 6,93 s |
| [Captura 05](capturas/05_pipeline.png) | PNG definitivo sustituido y revisado visualmente por el usuario; Pipeline corregido. SHA-256: `302cdaa36211c6ef05371b265302545e6f9604c472fba33b7035a7a6d9116e11` |
| [entrada_ficticia.png](entrada_ficticia.png) | Entrada de demostración, no documento ni entrada real |
| [audio_entrada_origen.txt](audio_entrada_origen.txt), [audio_entrada_sintetico.mp3](audio_entrada_sintetico.mp3) | Muestra sintética anterior, no grabación humana; MP3 decodificado en el navegador sin reproducirlo |
| [audio_respuesta.mp3](audio_respuesta.mp3), [transcripcion.txt](transcripcion.txt) | Audio de `s12-val-c-2c662f3b-428d-4907-bd1e-f978fa6acd5e`; transcripción también coincidente con otra validación anterior |
| [fuentes.json](fuentes.json), [informe_deep_research.md](informe_deep_research.md) | Ejecución anterior `s12-val-d-173b0684-f062-4d95-9ec4-1ecb83e9c461`, no la demostración final |
| [trazas.json](trazas.json), [validacion_resumen.json](validacion_resumen.json), [validacion_correccion.json](validacion_correccion.json) | Históricos conservados, incluidos errores previos y corrección de firma; no se mezclaron con la última investigación |
| `grafo.mmd/svg/png` | Regenerados desde el grafo actual; copias anteriores conservadas en `historico/` |
| Exportación `demostracion_final_recuperada.*` | Datos de la última investigación leídos de PostgreSQL, con procedencia explícita de cada tiempo |
| `validacion_tema/` | Conservada localmente y excluida de Git; captura automática auxiliar no válida para la entrega |

El inventario JSON registra hashes, tamaños, formato y comprobaciones de integridad. Las cinco primeras capturas permanecen byte a byte iguales. No se incluyeron grabaciones personales nuevas ni se sobrescribieron los informes/trazas históricos.

## 6. Pruebas

Comando completo: `python -m pytest tests --offline -q -ra`.

Última batería: **70 aprobadas, 0 fallidas, 0 errores, 3 omitidas en 36,73 s** según pytest. El campo `tests.time` del inventario conserva además la duración registrada por JUnit.

Omisiones, todas por incompatibilidad explícita con una ejecución sin proveedores:

1. `PromptRemotoTests::test_recuperacion_sustitucion_y_langchain`: requiere Langfuse remoto.
2. `PromptRemotoTests::test_la_version_2_no_cambia_production`: requiere Langfuse remoto.
3. `EjecucionGrafoTests::test_versiones_y_production_dejan_traza`: requiere modelo y trazas remotas.

La prueba PostgreSQL sí se ejecutó en un hilo nuevo y recuperó el estado en otro proceso. Se conservaron los tres hilos únicos `s12-pg-*` creados por las baterías completas del cierre. Las regresiones cubren las cuatro rutas, checkpoints anteriores, suma de latencias repetidas, pared persistida, catálogo pasado/hoy/próximo, fecha inválida, contexto del turno, coherencia texto/TTS y todas las aristas/condiciones compiladas.

Se conservaron 13 avisos de deprecación del SDK LangSmith sobre `asyncio.iscoroutinefunction`; no son fallos de pruebas.

La primera batería completa tuvo 69 aprobadas, 1 fallida y 3 omitidas (47,90 s): el nuevo modo offline había definido la variable histórica de trazado como `false`, lo que interfería con la prueba local de caché LangSmith. Se corrigió el aislamiento del entorno del runner, sin alterar esa prueba histórica; la batería completa volvió a pasar.

Comprobaciones adicionales:

- `python -m pip check`: sin requisitos rotos.
- `git diff --check`: sin errores. Otros 46 archivos de texto nuevos comprobados con `--no-index --check`, sin diagnósticos; se corrigió el validador para distinguir la salida 1 normal de archivos distintos de un error de whitespace.
- Comparación real de Mermaid, SVG y grafo compilado; integridad PNG/JSON/SVG.
- Hashes de los 23 hilos existentes antes del cierre: sin cambios en checkpoints, blobs ni escrituras.
- HTTP real: `.env`, `.env2` y README devuelven 403 por la API de archivos; el SVG permitido devuelve 200.
- MP3 originales decodificados en el navegador: entrada sintética 2,448 s y respuesta 46,176 s, sin reproducción.
- Recuperación real del hilo final y del Pipeline, con contadores/omisiones correctos y sin excepciones JavaScript de la aplicación.

No se da por aprobada la revalidación final del arrastre a 1920×1080 y 1366×768: el navegador integrado no mantuvo su viewport y sus interacciones de puntero no permitieron terminarla. La validación anterior del redimensionamiento a ambas resoluciones/temas se conserva como antecedente, no sustituye esta comprobación pendiente.

## 7. Auditoría y Git

- Rama `feat/multimodal-deep-research`, HEAD `6b0fb15`; base de `main` `2dafc3e`, tres commits históricos por delante.
- En la auditoría anterior, el worktree contenía cambios previos y nuevos sin staging. Posteriormente se preparó el staging; no se hizo commit ni push en este cierre documental.
- Se examinaron 113 archivos nuevos y versionados candidatos, no solo el diff. No se detectaron coincidencias con claves/contraseñas/URI reales del entorno ni material de clave privada/ADC en esos candidatos; no se mostraron valores de secretos.
- `.env`, `.env2`, `.venv`, `var/`, cachés y capturas auxiliares excluidos. No se copió ADC ni se modificó gcloud.
- Sin dependencias Python del repositorio RAG; no se modificó ese repositorio.
- PostgreSQL S12 independiente: configuración y binding reales en `127.0.0.1:5436`; no se reinició ni se eliminaron bases, volúmenes o conversaciones.
- Gradio solo local, `share=False`; lectura de archivos acotada. Observabilidad remota de S12 desactivada por defecto.
- Ninguna llamada de este cierre a Gemini, Tavily, TTS, Langfuse o LangSmith. La prueba offline bloquea red externa; inspecciones/exportaciones/recuperaciones usaron proveedores inertes o lecturas.

La auditoría es de los candidatos locales revisados, no una garantía universal frente a cualquier secreto desconocido o ataque. El `thread_id` sigue sin ser autenticación.

## 8. Revalidación pendiente y limitaciones

**Única revalidación pendiente:** repetir la comprobación visual exhaustiva de arrastre/restauración, scroll y legibilidad en ambos temas a 1920×1080 y 1366×768 fuera del navegador integrado.

Limitaciones conservadas: `ffmpeg`/`ffprobe` no estaban disponibles en el entorno del cierre. La comprobación inicial de MP3 con Gradio falló por esa ausencia; se verificó su integridad mediante decodificación real del navegador, sin instalar herramientas globales. Su instalación debe comprobarse antes de repetir cargas que Gradio deba convertir desde formatos no WAV. Los 6,93 s históricos no están en el checkpoint: su procedencia es la captura 04, no una medición reconstruida.

En la sesión anterior Gradio quedó activo en [http://127.0.0.1:7860](http://127.0.0.1:7860), con la última investigación recuperable y el Pipeline preparado. Solo se reinició Gradio, reutilizando el esquema de PostgreSQL existente.

## 9. Recomprobación de pared y separación de aristas

Revisión posterior solicitada tras la recuperación manual del hilo FIB:

- Lectura **solo lectura** de sus **12 checkpoints** originales: ninguno contiene `traza_ultimo_turno.duracion_total_s`. El último conserva nodos/búsquedas, pero no pared total. Se mantiene «No disponible en este turno»; no se reconstruyen los 6,93 s ni se modifica ningún checkpoint histórico.
- El usuario confirmó visualmente la ruta con `investigar`, omitidos, latencias individuales y contadores. Esto no equivale a la revalidación completa del resize en cuatro combinaciones.
- Se reforzó [test_s12.py](../../tests/test_s12.py): texto, audio y Deep Research recuperan la misma pared que se midió en su ejecución offline. PostgreSQL la recupera **exactamente desde otro proceso**, incluyendo su procedencia y la comprobación frente a la suma de nodos. No se cambiaron los nodos del agente ni su instrumentación.
- Se detectaron recorridos laterales coincidentes en el dibujo anterior. [diagrama.py](../../ui/diagrama.py) asigna ahora carriles y puertos diferentes a saltos/retornos. SVG y PNG siguen compartiendo geometría y las 14 aristas/condiciones originales; la flecha SVG hereda el color del tema. No se cambia el enrutamiento del grafo.
- La nueva regresión en [test_s12_ui.py](../../tests/test_s12_ui.py) comprueba sobre el SVG real una separación mínima de 8 unidades entre carriles y ausencia de tramos compartidos. En este grafo la separación resultante es 9,6 unidades; también pasan las comprobaciones de cajas y topología. El PNG regenerado se inspeccionó como archivo, no como captura de la interfaz.
- **Última batería correspondiente:** `python -m pytest tests/test_s12.py tests/test_s12_ui.py --offline -q -ra`: **39 aprobadas, 0 fallidas, 0 errores, 0 omitidas en 36,52 s** (JUnit: 36,495 s). `pip check` y `git diff --check` correctos; 13 avisos de deprecación ya conocidos. La primera pasada de esta revisión tenía 38 aprobadas antes de añadir la regresión de carriles.
- Las dos pasadas específicas añadieron dos hilos `s12-pg-*` de pruebas, conservados junto a los tres anteriores. No se alteraron las conversaciones de demostración.
- En esa revisión se regeneraron únicamente los SVG/PNG actuales y se conservaron las capturas y copias históricas. Se reinició **solo Gradio** para cargar el renderer; HTTP 200 y su configuración real sirvieron el SVG con los carriles nuevos. Posteriormente el usuario sustituyó y revisó la captura 05 definitiva.

**Revalidación visual aún no completada:** el navegador integrado declaró 1920×1080, pero su viewport real era 654×339. Se habilitó Computer Use con consentimiento; Chrome interrumpió repetidamente las acciones por actividad del usuario y el control seguro rechazó capturar la página con DevTools sin URL verificable. Se detuvo esa captura, sin sortear la restricción. El intento alternativo de abrir Edge agotó el tiempo y no dejó una ventana disponible. Por tanto, no se dan por verificadas las cuatro combinaciones de resolución/tema. La captura 05 definitiva fue sustituida y revisada visualmente después por el usuario.

La corrección geométrica y su entrega por el servidor se comprobaron en esa sesión; la revisión visual de legibilidad en ambos temas y del arrastre a 1920×1080 / 1366×768 sigue requiriendo un navegador disponible.
