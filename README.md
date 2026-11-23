# Caso práctico: Fine-tuning

Curso AI Engineer · Actividad 8. Clasificación de mensajes de soporte de EventHub.

## Objetivo

Saber cuándo merece la pena ajustar un modelo cerrado y cuándo basta con un buen prompt, y conocer el flujo real de un ajuste supervisado en Google Cloud.

## Qué se espera

Hay que ajustar un modelo Gemini para clasificar los mensajes que llegan al soporte de EventHub y compararlo con dos alternativas sin entrenamiento: Gemini base y Claude con ejemplos en el prompt. El resultado tiene que decir si el fine-tuning compensa en este caso.

Cada mensaje se clasifica en una de seis categorías y se extraen los datos clave en JSON:

| Campo | Valores |
| --- | --- |
| `categoria` | `devolucion`, `cambio_titular`, `estado_pedido`, `info_evento`, `incidencia_pago`, `otro` |
| `id_pedido` | identificador explícito, o `null` si no aparece |
| `evento` | nombre explícito del evento, o `null` si no aparece |
| `urgencia` | `baja`, `media`, `alta` |

### Parte 1. Dataset

1. Generar 150 mensajes de clientes realistas, con faltas de ortografía, mensajes largos y varios temas mezclados. Se pueden generar con un LLM, pero hay que revisarlos a mano.
2. Etiquetarlos con la salida JSON esperada y dividirlos en 120 de entrenamiento y 30 de test. El test no se usa nunca para entrenar.
3. Convertir el entrenamiento al JSONL de ajuste supervisado de Gemini: mensajes `user` y `model` dentro de `contents`.

### Parte 2. Línea base, sin entrenamiento

1. Gemini base: el mismo modelo que se va a ajustar, con un prompt de instrucciones y salida JSON estructurada.
2. Claude: un modelo actual de Anthropic, con las instrucciones y 10 ejemplos en el prompt (few-shot). Hay que activar el prompt caching para que los ejemplos no se cobren completos en cada llamada.
3. Ejecutar los 30 mensajes de test contra los dos.

### Parte 3. Fine-tuning de Gemini

1. Subir el JSONL a un bucket de Cloud Storage y lanzar un ajuste supervisado en Vertex AI con el SDK `google-genai`. El modelo base debe ser uno que admita ajuste supervisado según la documentación de Google Cloud, eligiendo el más pequeño disponible para que el coste sea mínimo.
2. Probar el modelo ajustado con el nivel de razonamiento más bajo que admita y anotar si cambian la precisión, el coste y la latencia.
3. Cuando termine, llamar al endpoint del modelo ajustado y ejecutar los mismos 30 mensajes de test.

### Entrega exigida

Una tabla con una fila por enfoque (Gemini base, Claude few-shot y Gemini ajustado) y estas columnas:

- precisión de la categoría
- porcentaje de JSON válido
- aciertos en la extracción del id de pedido
- coste estimado por cada 1.000 mensajes
- latencia media

Debajo, un párrafo con la recomendación para EventHub.

El ajuste supervisado se paga por tokens de entrenamiento. Con 120 ejemplos cortos y pocas épocas el coste es bajo. Anthropic no ofrece fine-tuning para sus modelos actuales, así que Claude compite con few-shot y prompt caching. Si no se puede activar la facturación de Google Cloud, la parte 3 puede hacerse con el fine-tuning de OpenAI y debe indicarse en este README. En esta entrega se usó Vertex AI.

## Entrega realizada

El desarrollo está en [javiz12188_EventHub_Gemini_Claude_FineTuning.ipynb](javiz12188_EventHub_Gemini_Claude_FineTuning.ipynb). El documento de entrega es [Caso práctico finetuning.pdf](Caso%20práctico%20finetuning.pdf).

Se usaron 150 mensajes sintéticos: 120 para entrenar y 30 reservados para test. Los tres enfoques se evaluaron sobre esos mismos 30 mensajes.

- **Gemini base.** `gemini-3.1-flash-lite` en Vertex AI, con el SDK `google-genai`. La elección inicial fue `gemini-2.5-flash-lite`; se sustituyó porque ese modelo había caducado. El prompt de clasificación pide JSON, con temperatura 0 y un máximo de 256 tokens de salida.
- **Gemini ajustado.** Ajuste supervisado de 3 épocas sobre un JSONL de 120 pares mensaje-respuesta en Cloud Storage (`gs://eventhub-gemini-claude-ft-datos`). El trabajo terminó y la inferencia se hizo contra el endpoint del modelo ajustado. Una primera prueba sin instrucciones no respetó el esquema; la evaluación final usa el mismo prompt que Gemini base. En el cuaderno no queda registrada una prueba aparte del nivel de razonamiento más bajo: la comparación se hizo con temperatura 0 y el prompt de clasificación.
- **Claude few-shot.** `claude-sonnet-4-6`, con 10 ejemplos tomados solo del entrenamiento (2 de `devolucion`, `cambio_titular`, `estado_pedido` e `info_evento`, y 1 de `incidencia_pago` y `otro`). Se descartó Haiku 4.5 porque el prompt de prueba tenía 1.320 tokens y su caché exige 4.096. Sonnet 4.6 sí reutilizó el prefijo: 1.248 tokens de creación de caché y lecturas posteriores.

Los tres enfoques acertaron el 100 % en categoría, id de pedido, evento, JSON válido y esquema. La diferencia aparece en la urgencia: 60 % Gemini base, 63,33 % Gemini ajustado y 90 % Claude.

### Tabla de resultados

Cifras de la entrega, medidas sobre los 30 mensajes de test. El coste es estimado por cada 1.000 mensajes.

| Enfoque | Categoría | JSON válido | ID de pedido | Coste / 1.000 mensajes (USD) | Latencia media (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gemini 3.1 Flash-Lite base | 100 % | 100 % | 100 % | 0,3025 | 0,850 |
| Gemini 3.1 Flash-Lite ajustado | 100 % | 100 % | 100 % | 0,4538 | 1,290 |
| Claude Sonnet 4.6 + caché | 100 % | 100 % | 100 % | 1,26212 | 1,009 |

El coste de Claude sale de [metricas_claude_eventhub.json](metricas_claude_eventhub.json). Categoría, JSON, id, urgencia y latencia de Gemini están en [metricas_gemini_eventhub.json](metricas_gemini_eventhub.json). Las predicciones guardadas están en [resultados_gemini_base.json](resultados_gemini_base.json) y [resultados_claude_eventhub.json](resultados_claude_eventhub.json).

## Recomendación para EventHub

Conviene una estrategia híbrida. Gemini 3.1 Flash-Lite base sirve para la clasificación inicial: es el más rápido y el de menor coste estimado, y en esta muestra no pierde categoría, pedido ni evento. Claude Sonnet 4.6, con 10 ejemplos y prompt caching, queda reservado para los casos en los que la urgencia importa, porque ahí llega al 90 % frente al 60 % y al 63,33 % de Gemini.

El fine-tuning de Gemini no mejora lo bastante como para justificar su mayor latencia y su mayor coste de inferencia. Antes de llevar esta combinación a producción habría que validarla con mensajes reales y medir el coste efectivo de ambos modelos. Estos resultados son de un conjunto sintético de 30 mensajes y no se pueden extrapolar tal cual.
