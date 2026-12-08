import asyncio
import unittest
from zgw_lab import Gateway


class ForwardingTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.connections = 0
        self.handlers = set()

        async def echo(reader, writer):
            task = asyncio.current_task()
            self.handlers.add(task)
            self.connections += 1
            writer.write(b'LAB-BANNER\n')
            await writer.drain()
            try:
                while chunk := await reader.read(65536):
                    writer.write(chunk)
                    await writer.drain()
            finally:
                writer.close()
                await writer.wait_closed()
                self.handlers.discard(task)
        self.upstream = await asyncio.start_server(echo, '127.0.0.1', 0)
        self.model = Gateway(self.upstream.sockets[0].getsockname()[1])
        self.gateway = await asyncio.start_server(self.model.handle, '127.0.0.1', 0)
        self.port = self.gateway.sockets[0].getsockname()[1]

    async def asyncTearDown(self):
        self.gateway.close()
        self.upstream.close()
        await self.gateway.wait_closed()
        await self.upstream.wait_closed()
        for task in tuple(self.handlers):
            task.cancel()
        await asyncio.gather(*self.handlers, return_exceptions=True)

    async def connect(self):
        return await asyncio.open_connection('127.0.0.1', self.port)

    async def test_denied_never_connects_upstream(self):
        reader, writer = await self.connect()
        self.assertEqual(await asyncio.wait_for(reader.read(), 2), b'')
        self.assertEqual(self.connections, 0)
        self.assertEqual(self.model.events, ['denied'])
        writer.close()
        await writer.wait_closed()

    async def test_allowed_bidirectional_and_half_close(self):
        self.model.allow = True
        reader, writer = await self.connect()
        self.assertEqual(await asyncio.wait_for(reader.readline(), 2), b'LAB-BANNER\n')
        payload = bytes(range(256)) * 1024
        writer.write(payload)
        await writer.drain()
        writer.write_eof()
        self.assertEqual(await asyncio.wait_for(reader.read(), 3), payload)
        self.assertEqual(self.model.events, ['forwarded'])
        writer.close()
        await writer.wait_closed()

    async def test_allowed_but_service_missing(self):
        self.model.allow = True
        self.upstream.close()
        await self.upstream.wait_closed()
        reader, writer = await self.connect()
        self.assertEqual(await asyncio.wait_for(reader.read(), 2), b'')
        self.assertEqual(self.model.events, ['upstream_unreachable'])
        writer.close()
        await writer.wait_closed()
