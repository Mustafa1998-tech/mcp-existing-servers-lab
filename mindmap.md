# الخريطة الذهنية للمشروع (Mind Map)

هذا الملف مكتوب بصيغة **Mermaid**. يعرضه GitHub تلقائيًا، ويمكنك لصق
المحتوى في <https://mermaid.live> أو فتحه بإضافة Mermaid في VS Code.

```mermaid
mindmap
  root((MCP Existing Servers Lab))
    MCP Basics
      Host
      Client
      Server
      JSON-RPC 2.0
      Tools / Resources / Prompts
    Transports
      STDIO
        subprocess
        stdin/stdout
        no network
        stderr for logs
      Streamable HTTP
        /mcp endpoint
        POST + GET + DELETE
        session id
        not legacy HTTP+SSE
    Client Lifecycle
      connect
      initialize
      list_tools
      call_tool
      close session
      close subprocess
    Async Python
      async def
      await
      asyncio.run
      async with
      I/O bound
    Modules
      stdio
        server.py
        client.py
      http
        server.py
        client.py
      context7
        client_stdio.py
        client_http.py
        common.py
      shared
        helpers.py
    Context7 MCP
      resolve-library-id
      query-docs
      CONTEXT7_API_KEY
      Angular
      ASP.NET Core
      FastMCP
      anonymous or API key
    Error Handling
      unknown tool
      invalid arguments
      connection failure
      401 authentication
      429 rate limit
    FastMCP renamed
      SDK 1.x FastMCP
      SDK 2.x MCPServer
    Security
      .env ignored by git
      localhost only
      validate arguments
      no shell from user input
```
