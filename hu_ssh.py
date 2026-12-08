#!/usr/bin/env python3
"""Read HU identification/IP over HSFZ, or check an explicit SSH endpoint.

Only fixed ReadDataByIdentifier requests are supported. No activation, login,
session change, flash, routing changes or automatic target scanning.
"""
import argparse
import ipaddress
import json
import socket
import struct
import sys
import time

MAX_FRAME = 65536
# Apple's <netinet/in.h> defines IP_BOUND_IF as 25. Python's socket module
# does not expose this constant on the macOS version used for the ENET tests.
DARWIN_IP_BOUND_IF = 25


class ProtocolError(Exception):
    pass


def frame(control, body):
    return struct.pack('>IH', len(body), control) + body


def receive_exact(sock, length, deadline):
    data = bytearray()
    while len(data) < length:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('Overall response deadline reached')
        sock.settimeout(remaining)
        part = sock.recv(length - len(data))
        if not part:
            raise ProtocolError('Connection closed before a complete response')
        data.extend(part)
    return bytes(data)


def read_did(sock, did, ecu=0x63, tester=0xf4, timeout=5):
    """Bounded exchange on a fresh connection; ACK is never a UDS success."""
    request = b'\x22' + did.to_bytes(2, 'big')
    packet = frame(1, bytes((tester, ecu)) + request)
    trace = [{'direction': 'tx', 'hex': packet.hex()}]
    result = {'did': f'0x{did:04X}', 'ecu': f'0x{ecu:02X}', 'trace': trace}
    try:
        sock.settimeout(timeout)
        sock.sendall(packet)
        deadline = time.monotonic() + timeout
        for _ in range(128):
            header = receive_exact(sock, 6, deadline)
            length, control = struct.unpack('>IH', header)
            if length > MAX_FRAME:
                raise ProtocolError(f'Oversize HSFZ frame: {length}')
            body = receive_exact(sock, length, deadline)
            trace.append({'direction': 'rx', 'hex': (header + body).hex()})
            if control >= 0x40:
                result.update(status='gateway_error', control=f'0x{control:04X}')
                return result
            if control == 2:  # Transport acknowledgement, not ECU response.
                continue
            if control != 1:
                continue
            if len(body) < 3:
                raise ProtocolError('Diagnostic frame lacks addresses/payload')
            if body[:2] != bytes((ecu, tester)):
                continue
            uds = body[2:]
            if uds[:2] == b'\x7f\x22':
                if len(uds) != 3:
                    raise ProtocolError('Malformed negative UDS response')
                if uds[2] == 0x78:
                    continue  # Pending does not extend the overall deadline.
                result.update(status='negative_response', nrc=f'0x{uds[2]:02X}')
                return result
            if uds[:3] == b'\x62' + request[1:]:
                result.update(status='positive_response', data_hex=uds[3:].hex())
                return result
        raise ProtocolError('Response frame limit reached')
    except TimeoutError as exc:
        result.update(status='timeout', error=str(exc))
    except (OSError, ProtocolError) as exc:
        result.update(status='transport_error', error=str(exc))
    return result


def ip_candidate(data):
    """MGU-like 172A layout is a hypothesis until verified for EntryEvo."""
    if len(data) != 13 or data[0] != 0:
        return {'layout': 'unknown', 'raw_hex': data.hex()}
    return {'layout': 'MGU-like; unverified for EntryEvo',
            'fields': [str(ipaddress.IPv4Address(data[i:i + 4]))
                       for i in (1, 5, 9)],
            'note': 'Candidate address, mask and third IPv4 field; no automatic probe.'}


def connect(target, port, source, timeout, interface_index=None):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.settimeout(timeout)
        if interface_index is not None:
            # A source bind alone does not select the egress interface when
            # macOS has competing routes for the link-local ENET subnet.
            sock.setsockopt(socket.IPPROTO_IP, DARWIN_IP_BOUND_IF, interface_index)
        sock.bind((source, 0))
        sock.connect((target, port))
        return sock
    except BaseException:
        sock.close()
        raise


def ssh_banner(sock, timeout):
    deadline = time.monotonic() + timeout
    buf = bytearray()
    total = 0
    while total < 8192:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('No SSH banner within deadline')
        sock.settimeout(remaining)
        chunk = sock.recv(min(1024, 8192 - total))
        if not chunk:
            return {'status': 'closed_without_ssh_banner'}
        total += len(chunk)
        buf.extend(chunk)
        while b'\n' in buf:
            line, _, tail = buf.partition(b'\n')
            buf = bytearray(tail)
            line = line.rstrip(b'\r')
            if line.startswith((b'SSH-2.0-', b'SSH-1.99-')):
                if len(line) > 253 or any(c < 32 or c > 126 for c in line):
                    return {'status': 'invalid_ssh_banner'}
                return {'status': 'ssh_banner', 'banner': line.decode('ascii'),
                        'authentication': 'not attempted',
                        'identity': 'endpoint not authenticated; HU identity unproven'}
    return {'status': 'no_ssh_banner_within_limit'}


def ipv4(text):
    try:
        ip = ipaddress.IPv4Address(text)
    except ipaddress.AddressValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
    if ip.is_unspecified or ip.is_multicast or int(ip) == 0xffffffff:
        raise argparse.ArgumentTypeError('Use a specific unicast IPv4 address')
    return str(ip)


def port(text):
    value = int(text)
    if not 1 <= value <= 65535:
        raise argparse.ArgumentTypeError('Port must be 1..65535')
    return value


def duration(text):
    value = float(text)
    if not 0 < value <= 60:
        raise argparse.ArgumentTypeError('Timeout must be >0 and <=60 seconds')
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    inspect = commands.add_parser('inspect', help='Read HU DIDs F101 and 172A via ZGW')
    inspect.add_argument('--gateway', type=ipv4, required=True)
    inspect.add_argument('--port', type=port, default=6801)
    probe = commands.add_parser('probe', help='Read banner at one explicit TCP endpoint')
    probe.add_argument('--target', type=ipv4, required=True)
    probe.add_argument('--port', type=port, default=22)
    for command in (inspect, probe):
        command.add_argument('--source', type=ipv4, required=True,
                             help='Local IPv4 address of ENET adapter (socket bind)')
        command.add_argument('--interface',
                             help='macOS ENET interface, e.g. en0 (IP_BOUND_IF)')
        command.add_argument('--timeout', type=duration, default=5)
        command.add_argument('--output', help='Write JSON to a NEW file; never overwrite')
        command.add_argument('--dry-run', action='store_true', help='Print plan without sockets')
    args = parser.parse_args(argv)
    interface_index = None
    if args.interface:
        if sys.platform != 'darwin':
            parser.error('--interface uses macOS IP_BOUND_IF and requires macOS')
        try:
            interface_index = socket.if_nametoindex(args.interface)
        except (OSError, ValueError) as exc:
            parser.error(f'unknown interface {args.interface!r}: {exc}')
    target = args.gateway if args.command == 'inspect' else args.target
    report = {'command': args.command, 'target': target, 'port': args.port,
              'source': args.source, 'dry_run': args.dry_run}
    if args.interface:
        report.update(interface=args.interface, interface_index=interface_index)
    if args.command == 'inspect':
        report['requests'] = ['22f101', '22172a']
        report['ecu'] = '0x63'
    # Reserve the output before contacting anything; fail rather than overwrite.
    output = open(args.output, 'x', encoding='utf-8') if args.output else None
    try:
        success = True
        if not args.dry_run and args.command == 'inspect':
            report['results'] = []
            for did in (0xf101, 0x172a):
                try:
                    with connect(target, args.port, args.source, args.timeout,
                                 interface_index) as sock:
                        item = read_did(sock, did, timeout=args.timeout)
                except OSError as exc:
                    item = {'did': f'0x{did:04X}', 'status': 'connect_error', 'error': str(exc)}
                if item['status'] == 'positive_response' and did == 0x172a:
                    item['interpretation'] = ip_candidate(bytes.fromhex(item['data_hex']))
                report['results'].append(item)
                success &= item['status'] == 'positive_response'
        elif not args.dry_run:
            connected = False
            try:
                with connect(target, args.port, args.source, args.timeout,
                             interface_index) as sock:
                    connected = True
                    report['result'] = ssh_banner(sock, args.timeout)
            except TimeoutError:
                report['result'] = {'status': 'banner_timeout' if connected else 'connect_timeout'}
            except ConnectionRefusedError:
                report['result'] = {'status': 'connection_refused'}
            except OSError as exc:
                report['result'] = {'status': 'network_error', 'error': str(exc)}
            report['tcp_connected'] = connected
            success = report['result']['status'] == 'ssh_banner'
        text = json.dumps(report, indent=2)
        if output:
            output.write(text + '\n')
        print(text)
        return 0 if success else 1
    finally:
        if output:
            output.close()


if __name__ == '__main__':
    raise SystemExit(main())
