# الوحدة الثانية: Streamable HTTP Transport

## ماذا نفعل؟

نبني خادم MCP صغيرًا باستخدام الـ API عالي المستوى في MCP Python SDK،
ونعرضه عبر **Streamable HTTP**، ثم نتصل به من عميل غير متزامن منفصل.

هذه هي الأدوات التي يعرضها الخادم:

| الأداة | الوظيفة |
|---|---|
| `get_server_info` | معلومات عن الخادم والنقل |
| `get_current_datetime` | التاريخ والوقت الحاليان |
| `calculate_sum` | جمع رقمين |
| `get_learning_message` | رسالة تعليمية عن موضوع |

## لماذا؟

لأن Streamable HTTP هو النقل الحديث المستخدم عندما يكون الخادم بعيدًا أو
يعمل كخدمة HTTP، وهو النقل الذي تستخدمه Context7 في وضعها المستضاف.
كما أنه يوضح الفرق العملي بين عملية محلية (STDIO) وخدمة عبر الشبكة.

## ملاحظة مهمة عن FastMCP

في **MCP Python SDK 2.x** تمت إعادة تسمية `FastMCP` إلى `MCPServer`:

```python
# SDK 1.x (قديم):
from mcp.server.fastmcp import FastMCP

# SDK 2.x (المستخدم هنا):
from mcp.server.mcpserver import MCPServer
```

الفكرة نفسها: API عالي المستوى يعتمد على الـ decorators، يبني الـ schema
من type hints وdocstring، ويدير بروتوكول MCP نيابة عنك. في هذا المختبر
نستخدم `MCPServer` لأن `mcp==2.4.0` هو الإصدار الحالي المثبت والمُتحقق منه.

## Streamable HTTP وليس HTTP+SSE القديم

- **Streamable HTTP (الحالي):** نقطة نهاية واحدة `/mcp`، طلبات POST تحمل
  رسائل JSON-RPC، ويمكن للخادم أن يرد بـ JSON أو بتيار SSE عند الحاجة.
  يدعم جلسات عبر ترويسة `Mcp-Session-Id` وإغلاق الجلسة عبر DELETE.
- **HTTP+SSE (القديم):** نقطتان (`/sse` و`/messages`)، تيار SSE دائم.
  لا نستخدمه في هذا المختبر.

## التشغيل

**الطرفية الأولى** — الخادم:

```powershell
python http\server.py
```

العنوان الافتراضي: `http://127.0.0.1:8000/mcp`

**الطرفية الثانية** — العميل:

```powershell
python http\client.py
```

لتغيير المنفذ:

```powershell
$env:MCP_HTTP_PORT = "8123"
python http\server.py
# في الطرفية الثانية:
$env:MCP_HTTP_URL = "http://127.0.0.1:8123/mcp"
python http\client.py
```

أو استخدم `--url` مع العميل.

## المخرجات المتوقعة (مختصرة من التشغيل الفعلي)

```text
MCP Streamable HTTP Transport Lab
Endpoint: http://127.0.0.1:8000/mcp
Transport: Streamable HTTP (single MCP endpoint)

--- 1) Initialize the MCP session ---
Server: MCP HTTP Demo Server 1.0.0
Negotiated protocol version: 2025-11-25

--- 2) Discover tools with list_tools() ---
Discovered 4 tool(s):
  1. get_server_info
  2. get_current_datetime
  3. calculate_sum
  4. get_learning_message

--- 5) Call calculate_sum with 12.5 and 7.5 ---
20.0
...
Session closed.
```

## كيف يعمل داخليًا؟

```python
async with streamable_http_client(url) as (read_stream, write_stream):
    async with ClientSession(read_stream, write_stream) as session:
        await session.initialize()
        tools = await session.list_tools()
        result = await session.call_tool("calculate_sum", {"a": 12.5, "b": 7.5})
```

- `streamable_http_client` يفتح الاتصال بـ `/mcp` ويعيد قناتَي MCP.
- الخادم (عبر uvicorn) يعالج كل طلب HTTP؛ سجلاته تظهر في طرفيته.
- عند الخروج، يرسل العميل DELETE لإنهاء الجلسة (يظهر في سجل الخادم:
  `DELETE /mcp HTTP/1.1 200 OK`).

## الأمان

- الخادم يرفض الاستماع على عنوان غير `localhost`.
- لا نفتح المنفذ على الشبكة العامة.
- لا تنفيذ لأوامر shell من مدخلات المستخدم؛ الأدوات دوال Python محددة.

## معالجة الأخطاء

- إذا لم يكن الخادم يعمل: رسالة `HTTP connection failed` مع تلميح للتشغيل،
  ورمز خروج `1`.
- أداة غير موجودة: نتيجة `is_error=True` تُطبع بوضوح.
- وسائط ناقصة: يرفضها التحقق (validation) ويعرض الخادم الخطأ.
