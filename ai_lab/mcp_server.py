"""Optional local MCP server; synthetic public fixtures only."""
from mcp.server.mcpserver import MCPServer
mcp=MCPServer("revenue-assurance-demo")
@mcp.tool()
def duplicate_usage() -> dict:
    """Return duplicate IDs from a fixed synthetic dataset; no external access."""
    events=["usage-1","usage-2","usage-1"]
    return {"duplicates":sorted({e for e in events if events.count(e)>1}),"source":"synthetic"}
if __name__=="__main__":
    mcp.run(transport="stdio")
