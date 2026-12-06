"""Resolve control hosts through authenticated WireGuard SOCKS only.

An unavailable Proton DNS server must not make a working tunnel unusable.
Fallbacks are numeric DNS endpoints reached through that same tunnel; neither
the system resolver nor a direct Internet socket is used. No DNS data is logged.
"""
import asyncio
import ipaddress
import json
import secrets
import struct

from configuration import BASE
from socks_udp import SocksUDP


class DNSResponseError(OSError):
    pass


def name_at(packet, offset):
    labels, seen, end = [], set(), None
    while True:
        if offset >= len(packet) or offset in seen or len(seen) >= 128:
            raise DNSResponseError('InvalidDNSName')
        seen.add(offset)
        size = packet[offset]
        if size & 0xc0 == 0xc0:
            if offset + 1 >= len(packet):
                raise DNSResponseError('InvalidDNSPointer')
            if end is None:
                end = offset + 2
            offset = ((size & 63) << 8) | packet[offset + 1]
            continue
        if size & 0xc0 or offset + size + 1 > len(packet):
            raise DNSResponseError('InvalidDNSLabel')
        offset += 1
        if not size:
            break
        labels.append(packet[offset:offset + size].lower())
        if sum(map(len, labels)) + len(labels) > 254:
            raise DNSResponseError('InvalidDNSName')
        offset += size
    return b'.'.join(labels), end if end is not None else offset


def answer(packet, query):
    if len(packet) < 12 or packet[:2] != query[:2]:
        raise DNSResponseError('InvalidDNSResponse')
    _, flags, questions, count, _, _ = struct.unpack_from('!6H', packet)
    if flags & 0xfa0f != 0x8000 or questions != 1 or not 1 <= count <= 128:
        raise DNSResponseError('UnusableDNSResponse')
    requested, _ = name_at(query, 12)
    question, offset = name_at(packet, 12)
    if question != requested or packet[offset:offset + 4] != b'\x00\x01\x00\x01':
        raise DNSResponseError('UnexpectedDNSQuestion')
    offset += 4
    aliases, addresses = {}, []
    for _ in range(count):
        owner, offset = name_at(packet, offset)
        if offset + 10 > len(packet):
            raise DNSResponseError('TruncatedDNSRecord')
        kind, cls, _, size = struct.unpack_from('!HHIH', packet, offset)
        offset += 10
        end = offset + size
        if end > len(packet):
            raise DNSResponseError('TruncatedDNSData')
        if cls == 1 and kind == 5:
            alias, consumed = name_at(packet, offset)
            if consumed != end:
                raise DNSResponseError('InvalidDNSAlias')
            aliases[owner] = alias
        elif cls == 1 and kind == 1 and size == 4:
            address = ipaddress.ip_address(packet[offset:end])
            if address.is_global:
                addresses.append((owner, str(address)))
        offset = end
    names = {requested}
    current = requested
    for _ in range(16):
        if current not in aliases:
            break
        current = aliases[current]
        if current in names:
            raise DNSResponseError('CyclicDNSAlias')
        names.add(current)
    result = list(dict.fromkeys(address for owner, address in addresses if owner in names))
    if not result:
        raise DNSResponseError('NoPublicDNSAnswer')
    return result


class TunnelDNS:
    def __init__(self, settings, base=BASE, stats=None, note=None):
        self.settings, self.base = settings, base
        self.stats = stats if stats is not None else {}
        self.note = note or (lambda *args, **kwargs: None)

    async def query(self, server, hostname, timeout):
        labels = hostname.encode('ascii').lower().split(b'.')
        if not labels or any(not 1 <= len(label) <= 63 for label in labels) or len(hostname) > 253:
            raise DNSResponseError('InvalidDNSHost')
        wire = b''.join(bytes([len(label)]) + label for label in labels) + b'\0'
        query = secrets.token_bytes(2) + b'\x01\x00\x00\x01' + bytes(6) + wire + b'\x00\x01\x00\x01'
        association = None
        try:
            association = await SocksUDP.create(self.settings['socksPort'], 'discord-stream', self.settings['nonce'])
            target = (str(ipaddress.ip_address(server)), 53)
            await association.send(target, query)
            deadline = asyncio.get_running_loop().time() + timeout
            while True:
                source, packet = await asyncio.wait_for(association.receive(), max(.001, deadline - asyncio.get_running_loop().time()))
                if source == target and packet[:2] == query[:2]:
                    return answer(packet, query)
                if asyncio.get_running_loop().time() >= deadline:
                    raise TimeoutError('TunnelDNSQueryTimeout')
        finally:
            if association is not None:
                await association.close()

    async def resolve(self, hostname):
        config = json.loads((self.base / 'private-core.json').read_text())
        primary = config['dns']['servers'][0]['server']
        servers = list(dict.fromkeys((primary, '1.1.1.1', '9.9.9.9')))
        for index, server in enumerate(servers):
            self.stats['dnsQueries'] = self.stats.get('dnsQueries', 0) + 1
            try:
                result = await asyncio.wait_for(self.query(server, hostname, 1 if index == 0 else 1.5), 3)
            except (OSError, ValueError, asyncio.TimeoutError):
                self.stats['dnsFailures'] = self.stats.get('dnsFailures', 0) + 1
                continue
            if index:
                self.stats['dnsFallbacks'] = self.stats.get('dnsFallbacks', 0) + 1
                self.note('dns-fallback')
            return result
        raise DNSResponseError('TunnelDNSUnavailable')
