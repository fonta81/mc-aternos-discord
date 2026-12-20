import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import aternos_server_bot as bot


class ConfigTests(unittest.TestCase):
    def base_env(self):
        return {
            "DISCORD_TOKEN": "token",
            "ATERNOS_USERNAME": "user",
            "ATERNOS_PASSWORD": "pass",
            "ATERNOS_SERVER_NAME": "mi-servidor.aternos.me",
        }

    def test_load_config_uses_defaults_and_normalizes_server_name(self):
        env = self.base_env()
        env["ATERNOS_SERVER_NAME"] = " https://Mi-Servidor.aternos.me:12345/path/ "

        cfg = bot.load_config(env)

        self.assertEqual(cfg.discord_token, "token")
        self.assertEqual(cfg.aternos_username, "user")
        self.assertEqual(cfg.aternos_password, "pass")
        self.assertEqual(cfg.server_name, "mi-servidor.aternos.me")
        self.assertEqual(cfg.channel_name, "bot-cmnds")
        self.assertEqual(cfg.start_timeout, 600.0)
        self.assertEqual(cfg.poll_interval, 5.0)
        self.assertEqual(cfg.ping_timeout, 5.0)

    def test_load_config_reads_optional_overrides(self):
        env = self.base_env()
        env.update(
            {
                "CHANNEL_NAME": "comandos",
                "START_TIMEOUT_SECONDS": "120",
                "STATUS_POLL_INTERVAL_SECONDS": "2.5",
                "PING_TIMEOUT_SECONDS": "1.5",
            }
        )

        cfg = bot.load_config(env)

        self.assertEqual(cfg.channel_name, "comandos")
        self.assertEqual(cfg.start_timeout, 120.0)
        self.assertEqual(cfg.poll_interval, 2.5)
        self.assertEqual(cfg.ping_timeout, 1.5)

    def test_load_config_missing_required_variable_names_it(self):
        env = self.base_env()
        del env["DISCORD_TOKEN"]

        with self.assertRaises(ValueError) as ctx:
            bot.load_config(env)

        self.assertIn("DISCORD_TOKEN", str(ctx.exception))

    def test_load_config_rejects_invalid_timeouts(self):
        for value in ("0", "-1", "abc"):
            with self.subTest(value=value):
                env = self.base_env()
                env["START_TIMEOUT_SECONDS"] = value
                with self.assertRaises(ValueError) as ctx:
                    bot.load_config(env)
                self.assertIn("START_TIMEOUT_SECONDS", str(ctx.exception))

    def test_normalize_server_name(self):
        self.assertEqual(
            bot.normalize_server_name("HTTPS://Foo.Aternos.me:1234/bar/"),
            "foo.aternos.me",
        )
        self.assertEqual(
            bot.normalize_server_name("foo.aternos.me."),
            "foo.aternos.me",
        )


class FindServerTests(unittest.TestCase):
    def make_server(self, domain):
        return SimpleNamespace(domain=domain, fetch=Mock())

    def test_find_server_matches_domain_after_fetch(self):
        other = self.make_server("otro.aternos.me")
        match = self.make_server("Mi-Servidor.aternos.me")
        client = SimpleNamespace(
            account=SimpleNamespace(list_servers=lambda: [other, match])
        )

        result = bot.find_server(client, "https://mi-servidor.aternos.me:25565")

        self.assertIs(result, match)
        other.fetch.assert_called_once()
        match.fetch.assert_called_once()

    def test_find_server_no_match_lists_available_domains(self):
        other = self.make_server("otro.aternos.me")
        client = SimpleNamespace(
            account=SimpleNamespace(list_servers=lambda: [other])
        )

        with self.assertRaises(RuntimeError) as ctx:
            bot.find_server(client, "no-existe.aternos.me")

        self.assertIn("no-existe.aternos.me", str(ctx.exception))
        self.assertIn("otro.aternos.me", str(ctx.exception))

    def test_find_server_without_servers_raises(self):
        client = SimpleNamespace(account=SimpleNamespace(list_servers=lambda: []))

        with self.assertRaises(RuntimeError):
            bot.find_server(client, "mi-servidor.aternos.me")


class FakeWss:
    def __init__(self):
        self.connected = False
        self.closed = False

    async def connect(self):
        self.connected = True

    async def close(self):
        self.closed = True


class FakeServer:
    def __init__(self, fail=False):
        self.wss_obj = FakeWss()
        self.autoconfirm = None
        self.started = False
        self.fail = fail

    def wss(self, autoconfirm=False):
        self.autoconfirm = autoconfirm
        return self.wss_obj

    def start(self):
        self.started = True
        if self.fail:
            raise RuntimeError("start failed")


class StartAndWaitTests(unittest.IsolatedAsyncioTestCase):
    async def test_returns_true_when_ping_comes_online(self):
        server = FakeServer()
        ping = AsyncMock(return_value=True)

        with patch.object(bot, "ping_server", ping):
            result = await bot.start_and_wait(
                server,
                "mi-servidor.aternos.me:25565",
                timeout=1,
                poll_interval=0.01,
                ping_timeout=0.5,
            )

        self.assertTrue(result)
        self.assertTrue(server.started)
        self.assertTrue(server.autoconfirm)
        self.assertTrue(server.wss_obj.connected)
        self.assertTrue(server.wss_obj.closed)
        ping.assert_awaited_with("mi-servidor.aternos.me:25565", 0.5)

    async def test_returns_false_when_timeout_expires(self):
        server = FakeServer()
        ping = AsyncMock(return_value=False)

        with patch.object(bot, "ping_server", ping):
            result = await bot.start_and_wait(
                server,
                "mi-servidor.aternos.me:25565",
                timeout=0.05,
                poll_interval=0.01,
                ping_timeout=0.5,
            )

        self.assertFalse(result)
        self.assertTrue(server.wss_obj.closed)
        self.assertGreaterEqual(ping.await_count, 1)

    async def test_closes_websocket_when_start_fails(self):
        server = FakeServer(fail=True)
        ping = AsyncMock(return_value=False)

        with patch.object(bot, "ping_server", ping):
            with self.assertRaises(RuntimeError):
                await bot.start_and_wait(
                    server,
                    "mi-servidor.aternos.me:25565",
                    timeout=1,
                    poll_interval=0.01,
                    ping_timeout=0.5,
                )

        self.assertTrue(server.wss_obj.closed)
        ping.assert_not_awaited()
