# Aternos Discord Bot Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Revivir el bot de Discord que inicia/detiene un servidor de Aternos con el stack actual, configuración por entorno y sin bloquear el loop.

**Architecture:** Un solo módulo `aternos_server_bot.py` con configuración validada, selección de servidor y arranque/espera como funciones/objeto testeables, y una subclase de `discord.Client` que despacha los comandos originales en el canal configurado. Logs y errores claros; operaciones síncronas de Aternos en hilos.

**Tech Stack:** Python 3.11, `discord.py` 2.7.x, `python-aternos` 3.0.6, `mcstatus` 15.x, `unittest` de la stdlib.

**Spec:** `docs/superpowers/specs/2026-12-20-aternos-bot-migration-design.md`

## Global Constraints

- Python 3.11 en `runtime.txt` (`python-3.11.9`); `python-aternos==3.0.6` requiere wheels/API de 3.11.
- Dependencias: `discord.py>=2.7,<3`, `python-aternos==3.0.6`, `mcstatus>=15,<16`.
- Variables obligatorias: `DISCORD_TOKEN`, `ATERNOS_USERNAME`, `ATERNOS_PASSWORD`, `ATERNOS_SERVER_NAME`.
- Variables opcionales con defaults: `CHANNEL_NAME=bot-cmnds`, `START_TIMEOUT_SECONDS=600`, `STATUS_POLL_INTERVAL_SECONDS=5`, `PING_TIMEOUT_SECONDS=5`.
- Comandos y canal por defecto se conservan: `?hello`, `?server_start`, `?server_stop`, `bot-cmnds`.
- Sin secretos hardcodeados, sin `bepis_bot.py`, sin botón/app de Heroku.
- El módulo debe poder importarse sin variables de entorno (el arranque ocurre solo en `main()` / `__main__`).

## Review Focus

- Variables de entorno ausentes o numéricas inválidas: debe fallar al arrancar con mensaje claro, no con `KeyError`/`ValueError` crudo.
- Mensajes en MD, de bots o en otro canal: se ignoran sin lanzar excepción (`message.channel.name` puede no existir).
- Dos comandos concurrentes: el segundo responde que hay una operación en curso en vez de lanzar otro `start`/`stop`.
- Servidor nunca online o `start()` falla: se cierra el websocket, se respeta el timeout y se informa el error en el canal.
- `ATERNOS_SERVER_NAME` no coincide con ningún dominio de la cuenta: error explícito listando dominios disponibles.

---

### Task 1: Configuración, selección de servidor y arranque/espera

**Files:**
- Create/modify: `aternos_server_bot.py` (reemplazo completo)
- Create: `tests/test_bot.py`

**Interfaces:**
- `Config` dataclass congelado: `discord_token`, `aternos_username`, `aternos_password`, `server_name`, `channel_name`, `start_timeout`, `poll_interval`, `ping_timeout`.
- `load_config(environ: Mapping[str, str]) -> Config` (lanza `ValueError` con mensaje claro).
- `normalize_server_name(value: str) -> str` (minúsculas, quita esquema/ruta/puerto/punto final).
- `find_server(client, server_name: str)` (llama `client.account.list_servers()`, `fetch()` a cada uno, compara `domain`, lanza `RuntimeError` si no hay servidores o no coincide).
- `async ping_server(address: str, timeout: float) -> bool` usando `JavaServer.lookup(address, timeout=timeout).async_status()` y capturando excepciones.
- `async start_and_wait(server, address: str, *, timeout: float, poll_interval: float, ping_timeout: float) -> bool`: abre `server.wss(autoconfirm=True)`, `await wss.connect()`, `await asyncio.to_thread(server.start)`, sondea `ping_server` hasta timeout, cierra `wss` en `finally`.
- Constantes de entorno y defaults.

- [ ] **Step 1: Escribir tests fallidos** en `tests/test_bot.py` usando `unittest.IsolatedAsyncioTestCase` para:
  - `load_config` feliz con defaults y normalización (`https://Mi-Servidor.aternos.me:1234/` -> `mi-servidor.aternos.me`).
  - `load_config` falla con mensaje claro si falta obligatoria y si timeout no es número positivo.
  - `find_server` elige el servidor cuyo `domain` coincide y falla listando dominios si no hay match.
  - `start_and_wait` devuelve `True` al primer ping online, `False` al agotar timeout, y llama `wss.close()` aunque `server.start` lance.
- [ ] **Step 2: Ejecutar tests y ver fallo** (`python -m unittest discover -s tests -v`) por módulo inexistente/funciones faltantes.
- [ ] **Step 3: Implementar** `aternos_server_bot.py` con config, discover, ping y start/wait; sin código Discord todavía salvo imports necesarios.
- [ ] **Step 4: Ejecutar tests** y ver todos PASS.
- [ ] **Step 5: Commit** (`feat: migrate config and aternos server control`).

### Task 2: Cliente de Discord y comandos

**Files:**
- Modify: `aternos_server_bot.py`
- Modify: `tests/test_bot.py`

**Interfaces:**
- `AternosDiscordBot(discord.Client)`:
  - `__init__(self, config: Config)`
  - `async get_server(self)` con caché y `asyncio.to_thread(find_server, ...)`
  - `on_ready`, `on_message` con `?hello`, `?server_start`, `?server_stop`
  - `asyncio.Lock` para serializar start/stop y responder ocupado si ya hay operación.
- `main() -> None`: carga config con `os.environ`, crea bot y llama `bot.run(config.discord_token)`.
- `if __name__ == "__main__": main()`.

- [ ] **Step 1: Añadir tests** de que importar el módulo sin env no falla y de que `main` no se ejecuta al importar.
- [ ] **Step 2: Ejecutar tests** y ver PASS/fallo esperado.
- [ ] **Step 3: Implementar** cliente, intents (`default()` + `message_content=True`), filtro de bots/MD/canal, respuestas y manejo de errores; usar `asyncio.to_thread` para `server.stop`; mensajes inicial/final en start; `logging` básico.
- [ ] **Step 4: Ejecutar** `python -m py_compile aternos_server_bot.py` y tests.
- [ ] **Step 5: Commit** (`feat: update discord bot commands for discord.py 2`).

### Task 3: Dependencias, despliegue y documentación

**Files:**
- Modify: `requirements.txt`, `runtime.txt`, `Procfile`, `README.md`
- Create: `.env.example`
- Delete: `app.json`

- [ ] **Step 1: Actualizar** `requirements.txt` (fijar solo dependencias directas y compatibles: `discord.py>=2.7,<3`, `python-aternos==3.0.6`, `mcstatus>=15,<16`), `runtime.txt` (`python-3.11.9`), `Procfile` (`worker: python aternos_server_bot.py`).
- [ ] **Step 2: Crear** `.env.example` con todas las variables y defaults; borrar `app.json`.
- [ ] **Step 3: Reescribir README** en español con requisitos (Python 3.11, Message Content Intent en Discord Developer Portal), instalación, variables, comandos, canal, despliegue Railway/Render/VPS y prueba manual; quitar Heroku y referencias al repo original que ya no aplican.
- [ ] **Step 4: Verificar** con `grep` que no queden secretos de ejemplo reales, `bepis_bot.py`, `paste-your-token-here` ni deploy de Heroku activo.
- [ ] **Step 5: Commit** (`docs: update deployment and setup instructions`).

### Task 4: Verificación integral

**Files:** ninguno nuevo.

- [ ] **Step 1: Crear venv Python 3.11 e instalar** `requirements.txt` (usar Python 3.11 real; en esta máquina instalar/obtener 3.11 si hace falta).
- [ ] **Step 2: Ejecutar** `python -m unittest discover -s tests -v`, `python -m py_compile aternos_server_bot.py` y `python -c "import aternos_server_bot"` sin variables de entorno.
- [ ] **Step 3: Arrancar sin env** y confirmar que falla limpiamente con mensaje de configuración faltante.
- [ ] **Step 4: Revisar** `git diff` final y estado limpio tras commit.
- [ ] **Step 5: Commit** si hubo ajustes de verificación (`fix: ...`) o actualizar plan checkboxes.
