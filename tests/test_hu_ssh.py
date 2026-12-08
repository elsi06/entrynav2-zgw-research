import contextlib
import io
import socket
import struct
import unittest
from unittest.mock import call, patch

from hu_ssh import DARWIN_IP_BOUND_IF, connect, frame, ip_candidate, main, read_did, ssh_banner


class Stream:
    def __init__(self, incoming, fragment=1):
        self.incoming = incoming
        self.fragment = fragment
        self.sent = []

    def settimeout(self, timeout):
        pass

    def sendall(self, data):
        self.sent.append(data)

    def recv(self, size):
        size = min(size, self.fragment)
        part, self.incoming = self.incoming[:size], self.incoming[size:]
        return part


class DiagnosticsTests(unittest.TestCase):
    def test_fragmented_ack_pending_wrong_ecu_and_wrong_did(self):
        sock = Stream(b''.join([
            frame(2, bytes.fromhex('f46322172a')),
            frame(1, bytes.fromhex('10f462172a00')),
            frame(1, bytes.fromhex('63f47f2278')),
            frame(1, bytes.fromhex('63f462f1011122')),
            frame(1, bytes.fromhex('63f462172a00c000020affffff0000000000')),
        ]))
        result = read_did(sock, 0x172a)
        self.assertEqual(sock.sent, [bytes.fromhex('000000050001f46322172a')])
        self.assertEqual(result['status'], 'positive_response')
        self.assertEqual(len(result['trace']), 6)
        self.assertEqual(ip_candidate(bytes.fromhex(result['data_hex']))['fields'][0],
                         '192.0.2.10')

    def test_ack_alone_is_not_success(self):
        result = read_did(Stream(frame(2, bytes.fromhex('f46322f101'))), 0xf101)
        self.assertEqual(result['status'], 'transport_error')

    def test_negative_response_and_gateway_error(self):
        result = read_did(Stream(frame(1, bytes.fromhex('63f47f2231'))), 0x172a)
        self.assertEqual(result['nrc'], '0x31')
        result = read_did(Stream(frame(0x43, b'')), 0x172a)
        self.assertEqual(result['status'], 'gateway_error')

    def test_oversize_frame_is_rejected_without_body_read(self):
        sock = Stream(struct.pack('>IH', 65537, 1) + b'untouched')
        self.assertEqual(read_did(sock, 0x172a)['status'], 'transport_error')
        self.assertEqual(sock.incoming, b'untouched')

    def test_pending_has_bounded_frame_count(self):
        pending = frame(1, bytes.fromhex('63f47f2278'))
        result = read_did(Stream(pending * 129, fragment=1024), 0x172a)
        self.assertEqual(result['status'], 'transport_error')
        self.assertIn('frame limit', result['error'])

    def test_unknown_ip_layout_is_not_guessed(self):
        self.assertEqual(ip_candidate(b'\x00' * 12)['layout'], 'unknown')

    def test_banner_with_fragmented_preamble_and_no_login(self):
        sock = Stream(b'Notice\r\nSSH-2.0-OpenSSH_6.2\r\n')
        result = ssh_banner(sock, 2)
        self.assertEqual(result['status'], 'ssh_banner')
        self.assertEqual(sock.sent, [])

    def test_non_ssh_and_control_characters_are_not_success(self):
        self.assertEqual(ssh_banner(Stream(b'HTTP/1.1 200 OK\r\n'), 2)['status'],
                         'closed_without_ssh_banner')
        self.assertEqual(ssh_banner(Stream(b'SSH-2.0-evil\x1b\r\n'), 2)['status'],
                         'invalid_ssh_banner')

    def test_dry_run_never_opens_socket(self):
        with patch('hu_ssh.socket.socket') as sock, contextlib.redirect_stdout(io.StringIO()):
            status = main(['inspect', '--gateway', '192.0.2.10',
                           '--source', '192.0.2.20', '--dry-run'])
        self.assertEqual(status, 0)
        sock.assert_not_called()

    def test_interface_binding_precedes_source_bind_and_connect(self):
        with patch('hu_ssh.socket.socket') as factory:
            sock = connect('192.0.2.10', 22, '192.0.2.20', 4, 14)
        self.assertIs(sock, factory.return_value)
        self.assertEqual(factory.return_value.mock_calls[:4], [
            call.settimeout(4),
            call.setsockopt(socket.IPPROTO_IP, DARWIN_IP_BOUND_IF, 14),
            call.bind(('192.0.2.20', 0)),
            call.connect(('192.0.2.10', 22)),
        ])

    def test_invalid_interface_is_rejected_before_socket(self):
        with patch('hu_ssh.sys.platform', 'darwin'), \
             patch('hu_ssh.socket.if_nametoindex', side_effect=OSError('not found')), \
             patch('hu_ssh.socket.socket') as sock, \
             contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                main(['probe', '--target', '192.0.2.10',
                      '--source', '192.0.2.20', '--interface', 'bad0'])
        sock.assert_not_called()

    def test_timeout_preserves_transmitted_request(self):
        sock = Stream(b'')
        sock.recv = lambda size: (_ for _ in ()).throw(TimeoutError('deadline'))
        result = read_did(sock, 0x172a)
        self.assertEqual(result['status'], 'timeout')
        self.assertEqual(len(result['trace']), 1)


if __name__ == '__main__':
    unittest.main()
