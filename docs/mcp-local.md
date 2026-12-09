# Local MCP adapter experiment

Use an isolated Python environment. Install a reviewed compatible release of the official `mcp` Python SDK, record the resolved version, then run `python -m ai_lab.mcp_server` over stdio using an MCP client. The only tool returns fixed synthetic data; no credentials, filesystem tools or network access are exposed by the tool. No automatic MCP configuration is enabled. SDK compatibility and protocol conformance have not been tested. See https://github.com/modelcontextprotocol/python-sdk for version-specific setup.
