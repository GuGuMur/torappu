import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from torappu import Version
from torappu.core import export_client, exporter, run_pipeline


class ExportClientTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.version = Version(client_version="2.8.01", res_version="test")

    async def test_export_runs_selected_tasks_and_returns_open_client(self):
        task = SimpleNamespace(name="GameData", resolve=AsyncMock(), func=AsyncMock())
        other = SimpleNamespace(
            name="ItemDemand", resolve=AsyncMock(), func=AsyncMock()
        )
        with (
            patch("torappu.core.Client", autospec=True) as client_type,
            patch("torappu.core.discover_tasks", return_value={0: [task, other]}),
        ):
            client = client_type.return_value
            client.diff.return_value = []
            task.resolve.return_value = {"client": client}
            result = await export_client(self.version, include=["GameData"])
            self.assertIs(result, client)
            client.init.assert_awaited_once()
            client.aclose.assert_not_awaited()
            task.func.assert_awaited_once_with(client=client)
            other.func.assert_not_awaited()
            await result.aclose()

    async def test_failed_export_and_completed_pipeline_close_clients(self):
        with (
            patch("torappu.core.Client", autospec=True) as client_type,
            patch("torappu.core.discover_tasks", return_value={}),
        ):
            client = client_type.return_value
            client.init.side_effect = RuntimeError("missing manifest")
            with self.assertRaisesRegex(RuntimeError, "missing manifest"):
                await exporter(self.version)
            client.aclose.assert_awaited_once()

            client.reset_mock(side_effect=True)
            self.assertEqual(await run_pipeline(self.version), [])
            client.aclose.assert_awaited_once()
