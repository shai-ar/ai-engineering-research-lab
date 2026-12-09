import asyncio
import unittest
from types import SimpleNamespace
from ai_lab.live_team import run_team
from ai_lab.mcp_client import evidence

class IntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_mcp_stdio(self):
        self.assertEqual(await asyncio.wait_for(evidence(),30),{"duplicates":["usage-1"],"source":"synthetic"})
    async def test_four_calls(self):
        calls=[]
        async def create(**kw):
            calls.append(kw)
            return SimpleNamespace(content=[SimpleNamespace(type="text",text="fixture report")])
        client=SimpleNamespace(messages=SimpleNamespace(create=create))
        result=await run_team(client,"fake",{"duplicates":["usage-1"],"source":"synthetic"})
        self.assertEqual(len(calls),4)
        self.assertEqual(len(result["reports"]),3)
        self.assertTrue(all(c["max_tokens"]==350 for c in calls))
    async def test_reject_unexpected_data(self):
        with self.assertRaises(ValueError):
            await run_team(None,"fake",{"source":"private"})
