#!/usr/bin/env python3
"""Loopback-only TCP gateway model. Does not execute BMW firmware."""
import argparse
import asyncio
import json


class Gateway:
    def __init__(self, upstream_port=2222, allow=False):
        self.upstream_port = upstream_port
        self.allow = allow
        self.events = []

    async def handle(self, reader, writer):
        remote = None
        try:
            if not self.allow:
                self.events.append('denied')
                return
            try:
                incoming, remote = await asyncio.wait_for(
                    asyncio.open_connection('127.0.0.1', self.upstream_port), 3)
            except (OSError, asyncio.TimeoutError):
                self.events.append('upstream_unreachable')
                return
            self.events.append('forwarded')

            async def copy(source, destination):
                while data := await source.read(65536):
                    destination.write(data)
                    await destination.drain()
                if destination.can_write_eof():
                    destination.write_eof()

            await asyncio.gather(copy(reader, remote), copy(incoming, writer))
        except (OSError, ConnectionError):
            self.events.append('connection_closed')
        finally:
            for stream in (remote, writer):
                if stream:
                    stream.close()
                    try:
                        await stream.wait_closed()
                    except OSError:
                        pass


async def serve(args):
    model = Gateway(args.upstream_port, args.allow_ssh)
    server = await asyncio.start_server(model.handle, '127.0.0.1', args.listen_port)
    print(json.dumps({'model': 'synthetic TCP forwarding, not ZGW firmware',
                      'listen': server.sockets[0].getsockname(),
                      'upstream': ['127.0.0.1', args.upstream_port],
                      'allow': model.allow}), flush=True)
    async with server:
        await server.serve_forever()


def port(value):
    number = int(value)
    if not 1024 <= number <= 65535:
        raise argparse.ArgumentTypeError('Use an unprivileged port between 1024 and 65535')
    return number


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--listen-port', type=port, default=12222)
    parser.add_argument('--upstream-port', type=port, default=2222)
    parser.add_argument('--allow-ssh', action='store_true', help='Allow the synthetic relay')
    args = parser.parse_args()
    try:
        asyncio.run(serve(args))
    except KeyboardInterrupt:
        pass
