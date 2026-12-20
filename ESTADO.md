# Estado de la migración — 2026-12-20

## Resumen

Migración del bot de Discord para Aternos completada (diseño **A, migración mínima fiel**). Las cuatro Tasks del plan están implementadas, verificadas y commiteadas en `master`.

- Diseño: `docs/superpowers/specs/2026-12-20-aternos-bot-migration-design.md`
- Plan: `docs/superpowers/plans/2026-12-20-aternos-bot-migration.md`
- Ledger interno: `.superpowers/sdd/2026-12-20-aternos-bot-migration/progress.md` (directorio ignorado por git)

## Commits

- `6f8054f` — spec de migración
- `e3dc6d2` — Task 1: config, selección de servidor, ping y `start_and_wait` + tests
- `a159564` — Task 2: cliente de Discord y comandos para discord.py 2
- `06cdc6c` — Task 3: dependencias, despliegue y documentación (borrado `app.json`)
- Step 5 de Task 4: plan marcado como completado y este estado actualizado
- Fix de revisión final: invalidar el servidor cacheado al fallar `start`/`stop` para permitir reintento de login

## Verificación final

Con Python 3.11.18 y `pip install -r requirements.txt`:
- `python -m unittest discover -s tests -v` → 24 tests OK (22 originales + 2 del fix de revisión)
- `python -m py_compile aternos_server_bot.py` → OK
- `python -c "import aternos_server_bot"` sin env → OK
- `python aternos_server_bot.py` sin env → `Error de configuración: Faltan variables de entorno obligatorias: DISCORD_TOKEN, ATERNOS_USERNAME, ATERNOS_PASSWORD, ATERNOS_SERVER_NAME` (exit 1)

## Variables de entorno

Obligatorias: `DISCORD_TOKEN`, `ATERNOS_USERNAME`, `ATERNOS_PASSWORD`, `ATERNOS_SERVER_NAME`.

Opcionales: `CHANNEL_NAME` (`bot-cmnds`), `START_TIMEOUT_SECONDS` (`600`), `STATUS_POLL_INTERVAL_SECONDS` (`5`), `PING_TIMEOUT_SECONDS` (`5`).

## Notas

- No se ha probado en vivo contra Discord/Aternos porque no hay credenciales reales; la verificación fue con tests unitarios/mocks y el README documenta la prueba manual.
- Para pruebas locales se usó Python 3.11 (python-build-standalone) en `/tmp/opencode/python311` y venv en `/tmp/opencode/venv311_verify`; fuera del repo.
