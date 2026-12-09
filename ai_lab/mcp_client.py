"""Exercise a real MCP stdio subprocess with the official SDK."""
import asyncio,json,sys
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
async def evidence():
    params=StdioServerParameters(command=sys.executable,args=["-m","ai_lab.mcp_server"])
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            tools=await session.list_tools()
            if {t.name for t in tools.tools}!={"duplicate_usage"}:
                raise RuntimeError("unexpected tool inventory")
            result=await session.call_tool("duplicate_usage",{})
            if result.is_error: raise RuntimeError("tool failed")
            data=json.loads(next(c.text for c in result.content if c.type=="text"))
            if data!={"duplicates":["usage-1"],"source":"synthetic"}:
                raise RuntimeError("unexpected evidence")
            return data
async def main():
    print(json.dumps(await asyncio.wait_for(evidence(),30)))
if __name__=="__main__": asyncio.run(main())
