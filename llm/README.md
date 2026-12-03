# IA explicativa de VERA

Esta capa adapta el pipeline LLM de CodeLoom para VERA. No reemplaza el scanner
determinista, los checks ni las pruebas de runtime: interpreta la evidencia y
propone cambios revisables.

La IA está apagada por defecto. Para una corrida local autorizada, configurar
el proceso del backend sin guardar la clave en el repositorio:

```text
VERA_LLM_ENABLED=true
VERA_LLM_PROVIDER=azure_openai
VERA_LLM_API_KEY=...
VERA_AZURE_OPENAI_ENDPOINT=https://...
VERA_LLM_MODEL=gpt-4o
```

También se admite `VERA_LLM_PROVIDER=anthropic` con `VERA_LLM_API_KEY`.
Los SDK son opcionales: el modo estático no los importa ni necesita red. Para
habilitar un proveedor real, instalar `llm/requirements-optional.txt` en el
mismo entorno que ejecuta el backend.

El dossier se limita a archivos de código seleccionados, redacta patrones de
secretos y registra solamente el modo, consumo, advertencias y rutas enviadas.
La redacción es heurística; no debe tratarse como garantía de privacidad.
Todas las propuestas quedan pendientes de revisión y no modifican el proyecto.
