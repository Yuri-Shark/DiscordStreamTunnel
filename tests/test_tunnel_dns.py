import asyncio
from contextlib import asynccontextmanager
import ipaddress
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from diagnostics import runtime_snapshot
from stream_relay import Relay
from tunnel_dns import TunnelDNS, DNSResponseError, answer, name_at


HOST = 'test.discord.media'
TARGET = 'wss://' + HOST + ':8443/?v=10'
WIRE = b'\x04test\x07discord\x05media\0'
QUERY = b'\x12\x34\x01\x00\x00\x01' + bytes(6) + WIRE + b'\0\x01\0\x01'


def record(owner, kind, data):
    return owner + struct.pack('!HHIH', kind, 1, 30, len(data)) + data


def response(query=QUERY, records=None, flags=0x8180):
    if records is None:
        records = [record(b'\xc0\x0c', 1, ipaddress.ip_address('1.1.1.1').packed)]
    return query[:2] + struct.pack('!5H', flags, 1, len(records), 0, 0) + query[12:] + b''.join(records)


class DNSParsingTests(unittest.TestCase):
    def test_compressed_answers_and_alias_chain(self):
        self.assertEqual(answer(response(), QUERY), ['1.1.1.1'])
        alias = b'\x05alias\xc0\x11'  # alias.discord.media
        rows = [record(b'\xc0\x0c', 5, alias), record(alias, 1, b'\x01\x01\x01\x01')]
        self.assertEqual(answer(response(records=rows), QUERY), ['1.1.1.1'])

    def test_rejects_mismatched_truncated_and_error_responses(self):
        cases = [b'', response()[:-1], b'\x00\x00' + response()[2:]]
        cases += [response(flags=value) for value in (0x0180, 0x8380, 0x8182, 0x8980)]
        cases += [response().replace(b'test', b'evil', 1)]
        for packet in cases:
            with self.subTest(packet=packet), self.assertRaises(DNSResponseError):
                answer(packet, QUERY)

    def test_rejects_unrelated_or_private_addresses_and_pointer_loops(self):
        for row in (record(b'\x04evil\0', 1, b'\x01\x01\x01\x01'),
                    record(b'\xc0\x0c', 1, b'\x7f\0\0\x01'),
                    record(b'\xc0\x0c', 5, b'\xc0\x0c')):
            with self.assertRaises(DNSResponseError):
                answer(response(records=[row]), QUERY)
        with self.assertRaises(DNSResponseError):
            name_at(b'\xc0\x00', 0)


class DNSFallbackTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.config = self.base / 'private-core.json'
        self.config.write_text(json.dumps({'dns': {'servers': [{'server': '10.2.0.1'}]}, 'secret': 'PRESERVE'}))
        self.settings = {'socksPort': 12345, 'nonce': 'synthetic'}
        self.dns = TunnelDNS(self.settings, self.base)

    def tearDown(self):
        self.temp.cleanup()

    async def test_working_proton_dns_remains_primary(self):
        self.dns.query = AsyncMock(return_value=['1.1.1.1'])
        self.assertEqual(await self.dns.resolve(HOST), ['1.1.1.1'])
        self.dns.query.assert_awaited_once_with('10.2.0.1', HOST, 1)
        self.assertNotIn('dnsFallbacks', self.dns.stats)

    async def test_failed_primary_uses_tunneled_backup_without_config_migration(self):
        before = self.config.read_bytes()
        self.dns.query = AsyncMock(side_effect=[TimeoutError(), ['1.1.1.1']])
        self.assertEqual(await self.dns.resolve(HOST), ['1.1.1.1'])
        self.assertEqual(self.dns.query.await_args_list[1].args[:2], ('1.1.1.1', HOST))
        self.assertEqual(self.dns.stats, {'dnsQueries': 2, 'dnsFailures': 1, 'dnsFallbacks': 1})
        self.assertEqual(self.config.read_bytes(), before)

    async def test_second_backup_and_total_failure_are_bounded(self):
        self.dns.query = AsyncMock(side_effect=[DNSResponseError(), TimeoutError(), ['9.9.9.9']])
        self.assertEqual(await self.dns.resolve(HOST), ['9.9.9.9'])
        self.assertEqual(self.dns.query.await_count, 3)
        self.dns.query = AsyncMock(side_effect=TimeoutError())
        with self.assertRaisesRegex(DNSResponseError, '^TunnelDNSUnavailable$'):
            await self.dns.resolve(HOST)
        self.assertEqual(self.dns.query.await_count, 3)

    async def test_cancelled_lookup_never_starts_a_backup(self):
        self.dns.query = AsyncMock(side_effect=asyncio.CancelledError())
        with self.assertRaises(asyncio.CancelledError):
            await self.dns.resolve(HOST)
        self.assertEqual(self.dns.query.await_count, 1)

    async def test_query_requires_matching_peer_and_id_and_closes_association(self):
        association = SimpleNamespace(send=AsyncMock(), close=AsyncMock())
        calls = 0
        async def receive():
            nonlocal calls
            calls += 1
            target, query = association.send.await_args.args
            if calls == 1:
                return ('8.8.8.8', 53), response(query)
            if calls == 2:
                return target, b'\0\0' + response(query)[2:]
            return target, response(query)
        association.receive = receive
        with patch('tunnel_dns.SocksUDP.create', AsyncMock(return_value=association)) as create:
            self.assertEqual(await self.dns.query('1.1.1.1', HOST, 1), ['1.1.1.1'])
        create.assert_awaited_once_with(12345, 'discord-stream', 'synthetic')
        self.assertEqual(calls, 3)
        association.close.assert_awaited_once()

    async def test_query_timeout_closes_association(self):
        association = SimpleNamespace(send=AsyncMock(), close=AsyncMock(), receive=AsyncMock(side_effect=TimeoutError()))
        with patch('tunnel_dns.SocksUDP.create', AsyncMock(return_value=association)):
            with self.assertRaises(TimeoutError):
                await self.dns.query('1.1.1.1', HOST, .01)
        association.close.assert_awaited_once()

    async def test_health_uses_backup_without_restarting_working_wireguard(self):
        core = SimpleNamespace(ensure=AsyncMock(), restart=AsyncMock(), running=True)
        relay = Relay(self.settings, core=core)
        relay.dns = self.dns
        self.dns.query = AsyncMock(side_effect=[TimeoutError(), ['1.1.1.1']])
        self.assertFalse(await relay.recover_tunnel(0))
        self.assertTrue(relay.tunnel_reachable)
        core.restart.assert_not_awaited()

    async def test_numeric_proxy_socket_keeps_original_tls_uri_and_is_closed(self):
        relay = Relay(self.settings)
        relay.dns.resolve = AsyncMock(return_value=['1.1.1.1'])
        sock = Mock()
        proxy = SimpleNamespace(connect=AsyncMock(return_value=sock))
        upstream = object()
        @asynccontextmanager
        async def connect(target, **options):
            self.assertEqual(target, TARGET)
            self.assertIs(options['sock'], sock)
            self.assertIsNone(options['proxy'])
            self.assertNotIn('ssl', options)  # websockets validates the original URI's certificate
            self.assertNotIn('server_hostname', options)
            yield upstream
        with patch('stream_relay.Proxy.from_url', return_value=proxy), patch('stream_relay.connect', connect):
            async with relay.connect_control(TARGET, proxy='socks5h://synthetic', open_timeout=5) as result:
                self.assertIs(result, upstream)
        proxy.connect.assert_awaited_once_with(dest_host='1.1.1.1', dest_port=8443, timeout=5)
        sock.close.assert_called_once()

    async def test_dns_failure_never_opens_a_direct_or_proxy_connection(self):
        relay = Relay(self.settings)
        relay.dns.resolve = AsyncMock(side_effect=DNSResponseError())
        proxy = SimpleNamespace(connect=AsyncMock())
        with patch('stream_relay.Proxy.from_url', return_value=proxy), patch('stream_relay.connect') as connect:
            with self.assertRaises(DNSResponseError):
                async with relay.connect_control(TARGET, proxy='socks5h://synthetic'):
                    self.fail('unreachable')
        proxy.connect.assert_not_awaited()
        connect.assert_not_called()

    async def test_real_socks_authentication_connects_numeric_answer_with_original_uri(self):
        seen = []
        async def socks(reader, writer):
            try:
                self.assertEqual(await reader.readexactly(4), b'\x05\x02\x00\x02')
                writer.write(b'\x05\x02');await writer.drain()
                version, size = await reader.readexactly(2)
                self.assertEqual(version, 1)
                self.assertEqual(await reader.readexactly(size), b'discord-stream')
                size = (await reader.readexactly(1))[0]
                self.assertEqual(await reader.readexactly(size), b'synthetic')
                writer.write(b'\x01\x00');await writer.drain()
                header = await reader.readexactly(4)
                self.assertEqual(header, b'\x05\x01\x00\x01')
                seen.append((str(ipaddress.ip_address(await reader.readexactly(4))),
                    struct.unpack('!H', await reader.readexactly(2))[0]))
                writer.write(b'\x05\x00\x00\x01\x7f\0\0\x01\x01\xbb' + b'proxied')
                await writer.drain();await reader.read()
            finally:
                writer.close();await writer.wait_closed()
        @asynccontextmanager
        async def websocket(target, **options):
            self.assertEqual(target, TARGET)
            self.assertEqual(await asyncio.get_running_loop().sock_recv(options['sock'], 7), b'proxied')
            yield object()
        relay = Relay(self.settings)
        relay.dns.resolve = AsyncMock(return_value=['1.1.1.1'])
        async with await asyncio.start_server(socks, '127.0.0.1', 0) as server:
            port = server.sockets[0].getsockname()[1]
            proxy = f'socks5h://discord-stream:synthetic@127.0.0.1:{port}'
            with patch('stream_relay.connect', websocket):
                async with relay.connect_control(TARGET, proxy=proxy):
                    pass
        self.assertEqual(seen, [('1.1.1.1', 8443)])

    async def test_failed_tls_handshake_releases_proxied_socket(self):
        relay = Relay(self.settings)
        relay.dns.resolve = AsyncMock(return_value=['1.1.1.1'])
        sock = Mock()
        proxy = SimpleNamespace(connect=AsyncMock(return_value=sock))
        @asynccontextmanager
        async def failed(*args, **kwargs):
            raise OSError('TLS failed')
            yield
        with patch('stream_relay.Proxy.from_url', return_value=proxy), patch('stream_relay.connect', failed):
            with self.assertRaises(OSError):
                async with relay.connect_control(TARGET, proxy='socks5h://synthetic'):
                    self.fail('unreachable')
        sock.close.assert_called_once()

    def test_diagnostics_expose_counters_without_queries(self):
        (self.base / 'status.json').write_text(json.dumps({'dnsQueries': 2, 'dnsFailures': 1, 'dnsFallbacks': 1,
            'dnsHostname': 'PRIVATE', 'recentEvents': [{'event': 'dns-fallback', 'hostname': 'PRIVATE'}]}))
        result = runtime_snapshot(self.base)
        self.assertEqual(result['dnsFallbacks'], 1)
        self.assertEqual(result['recentEvents'], [{'event': 'dns-fallback'}])
        self.assertNotIn('PRIVATE', json.dumps(result))
