# Modal para confirmar el borrado del historial

- **Tarea:** `T-20261204-006`
- **Gate:** `.agents/graph/gates/approved/2026-12-04-modal-borrar-historial.yml` (`89bf6148`, medium, aprobado por el usuario)
- **Rol:** executor
- **Estado:** implementada. Queda **en curso** hasta que el usuario la pruebe y confirme el `#done`. Es la primera tarea que usa a mano el flujo nuevo de `#run` (pasar a "en curso" y consultar el cierre), mientras se aprueba la regla en `T-20261204-008`.

## Qué se hizo

- La tarea se movió a `### Tareas en curso` al empezar. El hook pasó VERA-24 a **En curso** en Jira (12:33:49).
- `dashboard/frontend/src/App.tsx`:
  - El botón «Borrar análisis» ahora abre `ConfirmClearDialog` (estado `confirmingClear`) en vez de llamar directo a `clearAnalyses()`.
  - Se quitó `window.confirm` de `clearAnalyses()`. Ahora maneja `clearing` (botones deshabilitados mientras corre el `DELETE /api/analyses`) y siempre cierra el modal al terminar. El manejo de errores (`setError`) no cambió.
  - Nuevo `ConfirmClearDialog` con el mismo patrón que `AnalyzeDialog`: `.dialog-backdrop`, `section.dialog`, `role="dialog"`, `aria-modal`, `aria-labelledby` y `aria-describedby`. Tiene eyebrow «HISTORIAL LOCAL», título «Borrar historial», el texto de siempre y los botones «Cancelar» (`ghost-button`, foco inicial) y «Borrar historial» (`danger-button solid`; dice «Borrando…» mientras corre). Escape cancela, salvo durante el borrado.
- `dashboard/frontend/src/styles.css`: variante `.danger-button.solid` (fondo `--red`, texto oscuro, mismo tamaño que `.primary-button`) y estado `:disabled` para `.danger-button`.
- La API y lo que se borra no cambiaron.

## Verificación

- `npm run build` (tsc + vite) correcto.
- `grep` sin `window.confirm` ni `confirm(` en `dashboard/frontend/src`.
- El hook de diseño Impeccable no encontró problemas en `App.tsx` ni en `styles.css`.
- **Pendiente:** prueba manual del usuario. «Borrar análisis» debe abrir el modal; Cancelar y Escape no deben borrar; «Borrar historial» debe borrar igual que antes.
