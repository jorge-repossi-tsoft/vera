# Migracion de Jira API Token a OAuth 2.0 3LO

- **Gate:** `.agents/graph/gates/approved/2026-12-04-jira-oauth-migration.yml` (`17744d10-ba67-47de-a898-80c059ab392e`, severidad critical)
- **Rol:** executor
- **Alcance ejecutado:** soporte OAuth local para la integracion REST de Jira, renovacion de tokens y proteccion del mapping historico.

## Cambios

- `integrations/jira/config.py` ahora soporta `JIRA_AUTH_MODE=oauth`, cloud ID,
  client ID/secret, refresh token, callback local y scopes.
- `integrations/jira/oauth.py` implementa el login Authorization Code / 3LO,
  callback en `127.0.0.1`, descubrimiento de sitios accesibles, refresh token
  y rotacion atomica del refresh token en `.env`.
- `integrations/jira/client.py` usa Bearer OAuth contra
  `api.atlassian.com/ex/jira/<cloud-id>` y conserva Basic/API Token solo para
  compatibilidad explicita.
- `integrations/jira/sync.py` detecta mappings historicos sin sitio o de otro
  sitio y agrega `--reinitialize-site`, que crea un respaldo local y reinicia
  solo el proyecto seleccionado.
- `integrations/README.md` documenta la configuracion OAuth y el orden
  `login -> --check -> --dry-run -> sincronizacion real`.
- `tests/integrations/test_jira_oauth.py` cubre URL de autorizacion, intercambio
  de codigo, seleccion de sitio, refresh/rotacion y cliente Bearer.

## Seguridad y limites

- No se modifico Jira ni se crearon issues desde el codigo.
- No se escribieron credenciales en el repositorio ni se muestran tokens en
  stdout, errores o logs.
- `tasks.md` sigue siendo la fuente de verdad; MCP queda para consultas
  interactivas y no es el almacen de credenciales del hook Python.
- La primera sincronizacion contra `one-atlas-csoh.atlassian.net` queda pendiente
  de registrar la app OAuth, ejecutar login, respaldar/reinicializar el mapping
  y revisar el `--dry-run --backfill`.

## Verificacion

- `46 passed` en las pruebas de Jira existentes y OAuth.
- Suite completa: `112 passed, 3 xfailed`.
- `python -m compileall -q integrations/jira` correcto.
