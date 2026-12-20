# Migración mínima del bot de Discord para Aternos

## Intención y por qué

El bot permite a un grupo de amigos iniciar y detener su servidor de Minecraft en Aternos desde Discord, sin que el dueño entre a la web de Aternos. La idea y los comandos siguen siendo válidos, pero el proyecto es de 2022 y hoy no arranca por dependencias obsoletas, credenciales hardcodeadas, llamadas bloqueantes y un despliegue en Heroku que ya no existe.

## Objetivos

- Que el bot arranque y responda con el stack actual de Python, `discord.py` y `python-aternos`.
- Mantener el comportamiento original: canal `bot-cmnds`, comandos `?hello`, `?server_start` y `?server_stop`.
- Sacar credenciales y configuración del código a variables de entorno.
- Evitar bloquear el event loop de Discord durante el arranque o el sondeo del servidor.
- Dejar el proyecto listo para desplegar en un worker/Proceso (Railway, Render, VPS), no en Heroku.

## No objetivos

- Slash commands, cogs, modularización ni permisos por rol.
- Cambiar el nombre de los comandos o del canal por defecto.
- Integrar tests automatizados o CI.
- Gestionar aternos desde otro proveedor de hosting de Minecraft.

## Anti-objetivos

- Dejar secretos en el repositorio o en el código.
- Conservar `discord.py` 1.x o `python-aternos` 0.5 aunque “compilen”.
- Que un fallo de Aternos deje el bot colgado o desconectado de Discord.

## Restricciones

- Python 3.11 en `runtime.txt`: `python-aternos 3.0.6` fija `lxml==4.9.2` y `websockets==11.0.3`, que tienen wheels/API compatibles con 3.11 pero no con 3.12+.
- Discord exige activar **Message Content Intent** en el portal de desarrolladores; el bot debe declararlo en `Intents`.
- El deploy se hará por `Procfile` y configuración estándar; Heroku queda fuera.
- `python-aternos 3.0.6` no expone el nombre visible del servidor: la selección se hace comparando el dominio (`server.domain`, p. ej. `mi-servidor.aternos.me`) con `ATERNOS_SERVER_NAME` después de `fetch()`.
- No hay credenciales reales para probar contra Discord/Aternos en esta máquina; la verificación será sintáctica/importación y el README dejará claro cómo probar en vivo.

## Enfoques considerados

- **A. Migración mínima fiel (elegida)**: un solo archivo, mismos comandos, dependencias actualizadas, configuración por entorno, llamadas a Aternos en hilos, sondeo async con timeout, `Procfile` corregido.
- **B. Refactor moderno**: slash commands, módulos, permisos configurables y Docker. Más robusto pero cambia el uso y multiplica el trabajo; descartado para este objetivo.
- **C. Parchear solo `Procfile` y credenciales**: no viable porque las versiones fijas actuales fallan en Python moderno y no cumplen los requisitos actuales de Discord.

## Diseño (enfoque A)

- **Archivo único**: `aternos_server_bot.py` conserva la estructura de evento `on_message`, pero con `discord.Client(intents=...)` donde `intents = discord.Intents.default()` + `intents.message_content = True`.
- **Configuración por entorno**: `DISCORD_TOKEN`, `ATERNOS_USERNAME`, `ATERNOS_PASSWORD`, `ATERNOS_SERVER_NAME` (dominio, p. ej. `mi-servidor.aternos.me`), más opcionales `CHANNEL_NAME` (`bot-cmnds`), `START_TIMEOUT_SECONDS` (600), `STATUS_POLL_INTERVAL_SECONDS` (5) y `PING_TIMEOUT_SECONDS` (5). Si falta algo obligatorio o hay un valor inválido, el bot falla con un mensaje claro al iniciar.
- **Aternos**: crear el cliente con la API de `python-aternos 3.0.6` (`Client()`, `login()`, `account.list_servers()`, `server.fetch()`), seleccionar el servidor por dominio en vez de por índice `0`, usar `server.address` para el ping, y ejecutar login/selección/`start`/`stop` dentro de `asyncio.to_thread` para no bloquear el loop. Para confirmar el arranque en cola, abrir el websocket `server.wss(autoconfirm=True)` antes de `start()` y cerrarlo al terminar.
- **Comandos**: `?hello`, `?server_start`, `?server_stop`, solo en el canal configurado. Respuestas de éxito/error claras; si el servidor no aparece o no llega a estar online, se informa en vez de quedar en un `while True` infinito.
- **Sondeo**: usar `mcstatus` async con timeout (p. ej. `JavaServer.lookup(...).async_status()`) y un límite de intentos/tiempo configurable; si se agota, enviar mensaje de error.
- **Dependencias y despliegue**:
  - `discord.py>=2.7,<3`, `python-aternos==3.0.6`, `mcstatus>=15,<16` y Python 3.11 en `runtime.txt`.
  - `Procfile`: `worker: python aternos_server_bot.py`.
  - Eliminar el botón/app de Heroku y documentar deploy en Railway/Render/VPS con variables de entorno.
- **README**: actualizar configuración, variables de entorno, requisito del Message Content Intent, comandos y notas de uso.

## Verificación

1. Crear un entorno virtual e instalar `requirements.txt` sin errores.
2. `python -m py_compile aternos_server_bot.py`.
3. Importar el módulo sin ejecutar el bot (o comprobar que falla limpiamente sin variables de entorno).
4. Revisar que no queden secretos hardcodeados ni referencias a `bepis_bot.py` o Heroku en la configuración.
5. Prueba manual documentada: crear `.env`/variables, activar el intent en Discord, ejecutar y probar los tres comandos en el canal.
