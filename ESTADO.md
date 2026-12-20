# Estado de la migración — 2026-12-20

## Resumen

Migración del bot de Discord para Aternos (diseño elegido: **A, migración mínima fiel**).
El código principal y los tests ya están escritos y pasando, pero **la Task 2 aún no está commiteada** y faltan las Tasks 3 y 4 del plan.

- Diseño: `docs/superpowers/specs/2026-12-20-aternos-bot-migration-design.md`
- Plan: `docs/superpowers/plans/2026-12-20-aternos-bot-migration.md`
- Ledger interno: `.superpowers/sdd/2026-12-20-aternos-bot-migration/progress.md` (directorio ignorado por git)

## Dónde me quedé exactamente

Terminé de implementar la **Task 2 (cliente de Discord y comandos)** y de ejecutar su suite de tests:

```
/tmp/opencode/venv311/bin/python -m unittest discover -s tests -v
Ran 22 tests in 0.135s
OK
```

Falta:
1. Commitear `aternos_server_bot.py`, `tests/test_bot.py`, el cambio en el spec y el plan (Task 2).
2. Ejecutar Task 3: `requirements.txt`, `runtime.txt`, `Procfile`, `.env.example`, borrar `app.json`, actualizar `README.md`.
3. Ejecutar Task 4: verificación integral final y revisión del diff.

## Estado del repositorio

Commits ya hechos:
- `6f8054f` — spec de migración (luego editado sin commitear)
- `e3dc6d2` — Task 1: config, selección de servidor, ping y `start_and_wait` + tests

Cambios modificados/nuevos sin commitear:
- `aternos_server_bot.py` — Task 2 implementada (cliente Discord, comandos, `main`)
- `tests/test_bot.py` — tests de Task 1 y Task 2 (22 tests pasando)
- `docs/superpowers/specs/2026-12-20-aternos-bot-migration-design.md` — ajustes para `python-aternos 3.0.6` y Python 3.11
- `docs/superpowers/plans/2026-12-20-aternos-bot-migration.md` — plan nuevo sin commitear
- `ESTADO.md` — este archivo
- `__pycache__/` y `tests/__pycache__/` — generar ruido; añadir al `.gitignore` o borrar

## Qué hace ya el código

`aternos_server_bot.py`:
- `Config`, `load_config(environ)` y `normalize_server_name()`: validación por variables de entorno.
- `find_server(client, server_name)`: selecciona servidor por dominio comparando `server.domain` tras `fetch()`.
- `ping_server(address, timeout)` async con `mcstatus`.
- `start_and_wait(...)`: abre websocket `wss(autoconfirm=True)`, inicia en hilo, sondea con timeout y cierra siempre.
- `create_aternos_server(config)`: login y selección.
- `AternosDiscordBot`: intents con `message_content`, comandos `?hello`, `?server_start`, `?server_stop` en el canal configurado, lock para evitar operaciones concurrentes, errores reportados al canal.
- `main()`: carga configuración y arranca; falla con `SystemExit` claro si falta una variable.

## Variables de entorno previstas

Obligatorias:
- `DISCORD_TOKEN`
- `ATERNOS_USERNAME`
- `ATERNOS_PASSWORD`
- `ATERNOS_SERVER_NAME` (dominio, p. ej. `mi-servidor.aternos.me`)

Opcionales:
- `CHANNEL_NAME` (default `bot-cmnds`)
- `START_TIMEOUT_SECONDS` (default `600`)
- `STATUS_POLL_INTERVAL_SECONDS` (default `5`)
- `PING_TIMEOUT_SECONDS` (default `5`)

## Entorno usado para pruebas

Se instaló Python 3.11.18 y dependencias en `/tmp/opencode/venv311` (fuera del repo) con:
- `discord.py==2.7.1`
- `python-aternos==3.0.6`
- `mcstatus==15.0.1`

Si el venv temporal ya no existe, recrearlo con Python 3.11 (no usar 3.12+ porque `python-aternos 3.0.6` fija `lxml==4.9.2` y `websockets==11.0.3`, incompatibles).

## Pendiente / siguiente pasos concretos

1. Commit de Task 2:
   ```bash
   git add aternos_server_bot.py tests/test_bot.py docs/superpowers/specs/2026-12-20-aternos-bot-migration-design.md docs/superpowers/plans/2026-12-20-aternos-bot-migration.md ESTADO.md
   git commit -m "feat: update discord bot commands for discord.py 2"
   ```
   (y añadir `.superpowers/`/`__pycache__/` al `.gitignore` si se desea).
2. Task 3:
   - `requirements.txt`: `discord.py>=2.7,<3`, `python-aternos==3.0.6`, `mcstatus>=15,<16`
   - `runtime.txt`: `python-3.11.9`
   - `Procfile`: `worker: python aternos_server_bot.py`
   - `.env.example` con todas las variables
   - borrar `app.json`
   - reescribir `README.md` (Message Content Intent, variables, Railway/Render/VPS, quitar Heroku y secretos de ejemplo)
3. Task 4:
   - recrear venv Python 3.11 e instalar `requirements.txt`
   - `python -m unittest discover -s tests -v`
   - `python -m py_compile aternos_server_bot.py`
   - `python -c "import aternos_server_bot"` sin variables de entorno
   - arrancar sin env y confirmar error claro de configuración
   - `git diff` final y limpiar `__pycache__`

## Notas / decisiones tomadas

- Se usa `python-aternos 3.0.6` (no 2.x): es la última disponible, usa `Client().login()` y `client.account.list_servers()`, y fija `lxml==4.9.2`/`websockets==11.0.3`, por eso Python 3.11.
- No se ha probado en vivo contra Discord/Aternos porque no hay credenciales reales; la verificación fue con tests unitarios/mocks.
- El README original sigue diciendo Heroku y el `Procfile` sigue apuntando a `bepis_bot.py`; eso es justamente lo que corrige la Task 3.
- No se ha hecho review final del branch todavía (`executing-plans` la pide al final).
