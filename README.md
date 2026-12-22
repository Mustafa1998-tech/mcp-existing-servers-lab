# MCP Existing Servers Lab — مختبر تشغيل خوادم MCP موجودة

مختبر تعليمي عملي مستقل يعيد إنتاج أهداف مختبر
**Run Existing MCP Servers** من IBM Skills Network، دون الاعتماد عليه.

نتعلم فيه كيف يتصل **MCP client** حقيقي بخوادم MCP موجودة عبر
**STDIO** و**Streamable HTTP**، وكيف ينفّذ اكتشاف الأدوات واستدعاءها
بشكل غير متزامن (asynchronous)، وكيف نكامل **Context7 MCP Server**
لجلب وثائق حديثة لمكتبات مثل Angular وASP.NET Core وFastMCP.

> هذا المختبر تعليمي: لا يستخدم LLM ولا قاعدة بيانات ولا واجهة رسومية.
> العميل برنامج Python عادي يتكلم بروتوكول MCP.

---

## 1. ما هذا المختبر؟

مختبر من ثلاث وحدات:

| الوحدة | الهدف | النقل |
|---|---|---|
| `stdio/` | تشغيل خادم كعملية فرعية والاتصال به | STDIO |
| `http/` | تشغيل خادم FastMCP-style محلي والاتصال به | Streamable HTTP |
| `context7/` | الاتصال بخادم Context7 الحقيقي وجلب الوثائق | STDIO و HTTP |

سترى في كل وحدة نفس دورة حياة MCP تقريبًا:

```text
فتح النقل (transport)
      ↓
initialize()  → تفاوض على الإصدار والقدرات
      ↓
list_tools()  → اكتشاف الأدوات
      ↓
call_tool()   → تنفيذ أداة والحصول على النتيجة
      ↓
إغلاق الجلسة والنقل
```

---

## 2. المتطلبات المسبقة

| المتطلب | لماذا؟ | ملاحظات التحقق |
|---|---|---|
| Python 3.12+ | تشغيل المشروع | تم الاختبار على Python 3.15.1 |
| Node.js + npx | Context7 عبر STDIO فقط | تم التحقق: Node v26.12.1، npm 11.20.0 |
| اتصال بالإنترنت | Context7 hosted HTTP وتنزيل حزمة npx | مطلوب للوحدة الثالثة |
| PowerShell | أوامر التشغيل على Windows | بيئة الاختبار Windows |

لا تفترض أن أيًا منها مثبّت. تحقق أولًا:

```powershell
python --version
node --version
npx --version
```

إذا كان `python` غير موجود، جرّب:

```powershell
py --version
```

إذا لم يكن Node.js مثبتًا، ثبّته من <https://nodejs.org> (إصدار LTS).
Context7 عبر HTTP لا يحتاج Node.js، لكن Context7 عبر STDIO يحتاجه لأنه
يعمل بحزمة npm.

---

## 3. إعداد المشروع (PowerShell)

من داخل مجلد المشروع:

```powershell
# 1) التحقق من إصدار Python
python --version

# 2) إنشاء virtual environment
python -m venv .venv

# 3) تفعيلها
.\.venv\Scripts\Activate.ps1

# إذا منعت السياسة التفعيل مؤقتًا:
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# 4) تحديث pip وتثبيت الاعتماديات
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 5) إعداد متغيرات البيئة المحلية (اختياري لكنه مستحسن)
Copy-Item .env.example .env
```

ثم عدّل `.env` وأضف مفتاح Context7 إن كان لديك واحد. ملف `.env` مستبعد
من Git، ولا يحتوي المشروع على أي أسرار.

الاعتماديات المثبتة والمُتحقق منها:

```text
mcp==2.4.0
python-dotenv==1.2.4
```

---

## 4. المفاهيم الأساسية

### 4.1 ما هو MCP؟

**Model Context Protocol (MCP)** بروتوكول مفتوح يوحّد طريقة اتصال تطبيقات
الذكاء الاصطناعي بالأدوات والبيانات والخدمات. يعتمد على **JSON-RPC 2.0**
ويحدد دورة حياة الجلسة، واكتشاف القدرات، ونقل الرسائل عبر transports
مثل STDIO وStreamable HTTP.

المعمارية الأساسية:

```text
MCP Host (تطبيق مثل محرر أو chatbot)
   └── MCP Client  ←── البروتوكول ──→  MCP Server
                                          ├── Tools
                                          ├── Resources
                                          └── Prompts
```

### 4.2 ما هو MCP Client؟

المكوّن الذي يفتح الاتصال بخادم MCP، يهيّئ الجلسة، يكتشف القدرات، ويرسل
الطلبات. في هذا المختبر العميل هو ملف Python مثل `http/client.py`، وهو
يقوم بدور العميل داخل أي host.

### 4.3 ما هو MCP Server؟

برنامج يعرض قدرات (أدوات، موارد، prompts) عبر بروتوكول MCP. في وحدة
STDIO خادمنا عملية فرعية محلية، وفي وحدة HTTP خادم يعمل على المنفذ 8000،
وفي وحدة Context7 الخادم خدمة حقيقية موجودة مسبقًا.

### 4.4 ما هو MCP Tool؟

دالة يعرضها الخادم، لها:

- `name`: اسم فريد مثل `calculate_sum`.
- `description`: وصف يساعد العميل على اختيارها.
- `inputSchema`: مخطط JSON لوسائطها (يُبنى تلقائيًا من type hints في Python).

العميل يكتشفها عبر `list_tools()` ثم ينفّذها عبر `call_tool()`.

### 4.5 ما معنى STDIO؟

**Standard Input/Output**: العميل يشغّل الخادم كـ subprocess، وتنتقل رسائل MCP
عبر stdin وstdout لذلك العملية. لا شبكة ولا منافذ.

- مناسب للخوادم المحلية وأدوات سطر الأوامر.
- سجلّات الخادم يجب أن تذهب إلى stderr، لأن stdout مخصص للبروتوكول.

### 4.6 ما هو Streamable HTTP؟

Transport HTTP حديث لـ MCP:

- نقطة نهاية واحدة افتراضيًا: `/mcp`.
- العميل يرسل POST يحمل رسالة JSON-RPC.
- الخادم يرد بـ JSON أو بتيار SSE (Server-Sent Events) عند الحاجة.
- يدعم جلسات عبر ترويسة `Mcp-Session-Id`، وإنهاءها عبر DELETE.
- مناسب للخدمات البعيدة أو المحلية عبر HTTP.

هذا يختلف عن **HTTP+SSE القديم** الذي كان يستخدم نقطتين (`/sse` و`/messages`).

### 4.7 الفرق بين STDIO و HTTP

| الجانب | STDIO | Streamable HTTP |
|---|---|---|
| قناة النقل | stdin/stdout لعملية فرعية | طلبات HTTP إلى `/mcp` |
| هل يحتاج شبكة؟ | لا | نعم (محلي أو بعيد) |
| المنفذ | لا يوجد | مثل 8000 |
| بدء الخادم | العميل يشغّله | تشغله يدويًا/خدمة |
| الأنسب لـ | أدوات محلية، CLI، desktop | خدمات، خوادم بعيدة، SaaS |
| العزل | نفس الجهاز/المستخدم | حدود شبكة واضحة |

### 4.8 ما الذي يفعله FastMCP؟

**FastMCP** هو API عالي المستوى فوق SDK الرسمي، يوفّر:

- `@mcp.tool()` لتحويل دالة Python إلى MCP tool.
- توليد الـ schema من type hints وdocstring.
- تشغيل الخادم عبر transports مختلفة.

**تحديث مهم (تم التحقق منه):** في **MCP Python SDK 2.x** أُعيدت تسمية
`FastMCP` إلى `MCPServer` داخل `mcp.server.mcpserver`. الكود هنا يستخدم
`MCPServer` مع `mcp==2.4.0`. إن كنت تتابع شرحًا قديمًا:

```python
# SDK 1.x:
from mcp.server.fastmcp import FastMCP

# SDK 2.x:
from mcp.server.mcpserver import MCPServer
```

الفكرة التعليمية واحدة: server decorators + schema تلقائي + transports.

### 4.9 ما هو Context7؟

خدمة توفر وثائق وأمثلة كود حديثة للمكتبات، وتُعرض عبر خادم MCP حقيقي.
أداتها الأساسية:

- `resolve-library-id`: يحوّل اسم مكتبة إلى معرّف مثل `/angular/angular`.
- `query-docs`: يجلب الوثائق لمعرّف معين وسؤال محدد.

### 4.10 كيف تعمل list_tools()؟

العميل يرسل طلب JSON-RPC بالطريقة `tools/list`، ثم يستقبل قائمة أدوات،
كل أداة فيها `name` و`description` و`inputSchema`. هذه الخطوة لا تنفّذ شيئًا؛
إنها فقط "ما المتاح؟". الـ SDK يعرضها كـ `await session.list_tools()`.

### 4.11 كيف تعمل call_tool()؟

العميل يرسل `tools/call` مع اسم الأداة ووسائط JSON. الخادم:

1. يتحقق من وجود الأداة.
2. يتحقق من الوسائط حسب الـ schema.
3. ينفّذ الدالة.
4. يعيد `CallToolResult` يحتوي محتوى نصيًا أو منظمًا، وقد يحتوي
   `is_error=True` عند فشل التنفيذ.

في الـ SDK: `await session.call_tool("calculate_sum", {"a": 2, "b": 3})`.

### 4.12 لماذا البرمجة غير المتزامنة؟

لأن MCP يقوم بعمليات إدخال/إخراج: قراءة وكتابة عبر pipes أو HTTP، وانتظار
ردود الخادم. `async/await` يسمح للبرنامج بالانتظار دون حجب الموارد، وهو نموذج
الـ SDK بالكامل.

المفاهيم المستخدمة:

- `async def`: تعريف دالة غير متزامنة.
- `await`: انتظار نتيجة عملية غير متزامنة.
- `asyncio.run()`: إنشاء event loop وتشغيل البرنامج ثم إغلاقه.
- `async with`: async context manager يضمن التنظيف (إغلاق الجلسة والعملية).

لا نستخدم concurrency معقدة: تسلسل بسيط من العمليات بـ `await`.

---

## 5. بنية المشروع

```text
MCP-Existing-Servers-Lab/
│
├── README.md                 ← هذا الملف (بالعربية)
├── mindmap.md                ← خريطة ذهنية بصيغة Mermaid
├── requirements.txt
├── .env.example
├── .gitignore
│
├── stdio/
│   ├── client.py             ← عميل STDIO
│   ├── server.py             ← خادم تعليمي محلي يُشغّل كعملية فرعية
│   └── README.md
│
├── http/
│   ├── server.py             ← خادم Streamable HTTP
│   ├── client.py             ← عميل Streamable HTTP
│   └── README.md
│
├── context7/
│   ├── client_stdio.py       ← Context7 عبر STDIO
│   ├── client_http.py        ← Context7 عبر Streamable HTTP
│   ├── common.py             ← المنطق المشترك للعميلين
│   └── README.md
│
└── shared/
    └── helpers.py            ← أدوات مساعدة للطباعة ومعالجة الأخطاء
```

---

## 6. الوحدة الأولى: STDIO

### ماذا نفعل؟

نشغّل `stdio/server.py` كعملية فرعية عبر `stdio_client`، نهيّئ الجلسة،
نكتشف الأدوات، ننفّذ `add_numbers` و`echo`، ثم نجرّب أداة غير موجودة
ووسائط غير صالحة.

### لماذا؟

لفهم الفرق بين "تشغيل برنامج" و"الاتصال به عبر transport بروتوكولي"،
ولرؤية دورة الحياة كاملة بأقل تعقيد شبكي.

### كيف يعمل داخليًا؟

- `StdioServerParameters` تصف الأمر: `python stdio/server.py`.
- `stdio_client` تشغّل العملية وتربط stdin/stdout بقناتَي MCP.
- `ClientSession` تتكلم JSON-RPC 2.0 عبر القناتين.
- الخروج من `async with` يغلق الجلسة ثم ينهي العملية.

### التشغيل

```powershell
python stdio\client.py
```

### المخرجات المتوقعة (مختصرة)

```text
Server: MCP STDIO Demo Server 1.0.0
Negotiated protocol version: 2025-11-25
Discovered 3 tool(s): echo, add_numbers, get_server_info
12.0
Hello from STDIO
[TOOL ERROR] Unknown tool: does_not_exist
[TOOL ERROR] Error executing tool echo
Session closed and server subprocess stopped.
```

### شرح كود مهم

```python
server_params = StdioServerParameters(
    command=sys.executable,
    args=[str(SERVER_SCRIPT)],
    cwd=str(PROJECT_ROOT),
)
async with stdio_client(server_params) as (read_stream, write_stream):
    async with ClientSession(read_stream, write_stream) as session:
        await session.initialize()
```

`sys.executable` يضمن استخدام نفس Python الخاص بالـ venv. و`cwd` يضمن أن
المسارات النسبية تعمل من جذر المشروع.

### ما تعلمناه

STDIO مجرد نقل لرسائل البروتوكول، وأن إغلاق الجلسة والعملية جزء من التصميم
الصحيح وليس تفصيلًا ثانويًا.

---

## 7. الوحدة الثانية: Streamable HTTP

### ماذا نفعل؟

نبني خادمًا محليًا يعرض أربع أدوات، نشغّله على
`http://127.0.0.1:8000/mcp`، ثم نتصل به من عميل منفصل.

### لماذا؟

لأن معظم خوادم MCP الحقيقية (مثل Context7 المستضاف) تُستخدم عبر HTTP،
ولأن هذا يعلّمنا الفصل بين الخادم والعميل كعمليتين مستقلتين.

### كيف يعمل داخليًا؟

- `MCPServer` يبني تطبيق Starlette/ASGI ويعرضه عبر uvicorn.
- `mcp.run(transport="streamable-http", host=..., port=...)` يشغّل النقل الحالي.
- العميل يستخدم `streamable_http_client(url)`.
- عند الانتهاء يرسل العميل DELETE لإنهاء الجلسة (يظهر في سجل الخادم).

### التشغيل

```powershell
# الطرفية الأولى:
python http\server.py

# الطرفية الثانية:
python http\client.py
```

### المخرجات المتوقعة (مختصرة)

```text
Server: MCP HTTP Demo Server 1.0.0
Discovered 4 tool(s): get_server_info, get_current_datetime, calculate_sum, get_learning_message
20.0
Learning about Streamable HTTP: ...
Session closed.
```

### شرح كود مهم

```python
@mcp.tool()
def calculate_sum(a: float, b: float) -> float:
    """Add two numbers."""
    return a + b
```

الـ decorator يستخرج الاسم والوصف والـ schema من الدالة نفسها، ثم:

```python
mcp.run(transport="streamable-http", host="127.0.0.1", port=8000)
```

### ما تعلمناه

كيف نعرض خادمًا عبر HTTP، وأن Streamable HTTP هو النقل الحديث بنقطة `/mcp`
واحدة، مع جلسات وإغلاق نظيف.

---

## 8. الوحدة الثالثة: Context7

### ماذا نفعل؟

نتصل بخادم Context7 الحقيقي عبر النقلين الرسميين:

- STDIO: `npx -y @upstash/context7-mcp`
- HTTP: `https://mcp.context7.com/mcp`

نكتشف `resolve-library-id` و`query-docs`، ثم نجلب وثائق لـ:

- Angular: `How do I create a standalone component with signals?`
- ASP.NET Core: `How do I add custom middleware to the request pipeline?`
- FastMCP: `How do I define a tool with type hints?`

### لماذا؟

لتجربة خادم MCP حقيقي موجود مسبقًا، وفهم كيف تحصل التطبيقات على وثائق
حديثة بدل الاعتماد على ذاكرة النموذج.

### كيف يعمل داخليًا؟

1. نفتح النقل (عملية npx أو اتصال HTTP).
2. `initialize()` يتفاوض مع Context7.
3. `list_tools()` يعيد الأداتين.
4. لكل مكتبة: `resolve-library-id` ثم `query-docs`.
5. نستخرج المعرّف من سطر `Context7-compatible library ID: ...`.
6. نطبع مقتطفًا من الوثائق (حد افتراضي 3500 حرف).

### مفتاح API

اختياري وموصى به. أنشئه من <https://context7.com/dashboard>. يُقرأ من
`CONTEXT7_API_KEY`:

- STDIO: يمرَّر في بيئة العملية الفرعية.
- HTTP: ترويسة `Authorization: Bearer ...`.

لا يُطبع المفتاح ولا يُخزَّن في الكود.

### التشغيل

```powershell
python context7\client_stdio.py
python context7\client_http.py

# للتحكم في طول المخرجات:
python context7\client_http.py --max-chars 1500
```

### المخرجات المتوقعة (مختصرة)

```text
Connected to Context7: Context7 4.9.16
Discovered 2 tool(s): resolve-library-id, query-docs
Library: Angular
Resolved library ID: /websites/angular_dev
Documentation excerpt:
### Angular 22 Component with Signals (TypeScript)
...
Library: ASP.NET Core
Resolved library ID: /dotnet/aspnetcore.docs
...
Library: FastMCP
Resolved library ID: /prefecthq/fastmcp
...
All documentation lookups succeeded.
```

### ما تعلمناه

أن نفس منطق MCP يعمل مع خادم خارجي حقيقي، وأن الفرق بين النقلين يبقى
في طبقة الاتصال فقط، بينما يبقى `list_tools` و`call_tool` كما هما.

---

## 9. تشغيل كل الوحدات (ملخص PowerShell)

```powershell
# التحقق
python --version
node --version

# الإعداد
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env

# 1) STDIO
python stdio\client.py

# 2) HTTP: طرفية أولى
python http\server.py

# 2) HTTP: طرفية ثانية
python http\client.py

# 3) Context7
python context7\client_stdio.py
python context7\client_http.py
```

---

## 10. نتائج الاختبار الفعلية

تم التشغيل في **2026-12-22** على Windows، بـ:

- Python 3.15.1 (المشروع يدعم 3.12+)
- `mcp==2.4.0`، `python-dotenv==1.2.4`
- Node.js v26.12.1، npm 11.20.0
- Context7 MCP v4.9.16 (الخدمة تُحدّث نفسها؛ لوحظ 4.9.15 ثم 4.9.16)
- إصدار بروتوكول MCP المتفاوض عليه: `2025-11-25`

| الاختبار | النتيجة |
|---|---|
| STDIO: الاتصال والتهيئة واكتشاف 3 أدوات | ✅ نجح |
| STDIO: تنفيذ `add_numbers` و`echo` | ✅ نجح (`12.0`, `Hello from STDIO`) |
| STDIO: أداة غير موجودة | ✅ عولجت (`is_error=True`) |
| STDIO: وسائط غير صالحة | ✅ عولجت |
| STDIO: فشل اتصال (ملف الخادم مفقود) | ✅ رسالة واضحة ورمز خروج 1 |
| HTTP: تشغيل الخادم والاتصال به | ✅ نجح |
| HTTP: اكتشاف 4 أدوات وتنفيذها | ✅ نجح (`20.0` للناتج) |
| HTTP: أداة غير موجودة ووسائط ناقصة | ✅ عولجت |
| HTTP: إغلاق الجلسة (DELETE) | ✅ ظهر في سجل الخادم `DELETE /mcp 200 OK` |
| HTTP: فشل الاتصال (الخادم متوقف) | ✅ رسالة واضحة ورمز خروج 1 |
| Context7 STDIO: الاتصال واكتشاف الأداتين | ✅ نجح |
| Context7 STDIO: وثائق Angular وASP.NET Core وFastMCP | ✅ نجح |
| Context7 HTTP: الاتصال واكتشاف الأداتين | ✅ نجح |
| Context7 HTTP: وثائق المكتبات الثلاث | ✅ نجح |
| Context7: مفتاح API غير صالح | ✅ عولج برسالة وتلميح |
| Context7: مفتاح API صالح عبر HTTP وSTDIO | ✅ نجح جلب الوثائق للنقلين |

**تمييز مهم:** الوظائف المحلية (STDIO وHTTP) تم التحقق منها بالكامل.
تكامل Context7 تم التحقق منه فعليًا عبر النقلين: أولًا بالوصول المجهول،
ثم بمفتاح API صالح. كما اختُبر مسار المفتاح غير الصالح. لا ندّعي نجاح ما لم يُنفَّذ.

---

## 11. استكشاف الأخطاء وإصلاحها

| المشكلة | السبب المحتمل | الحل |
|---|---|---|
| `python` غير معروف | Python غير مثبت أو غير في PATH | ثبّت Python أو استخدم `py` |
| `Activate.ps1 cannot be loaded` | Execution Policy | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| `ModuleNotFoundError: No module named 'mcp'` | الـ venv غير مفعّل أو الاعتماديات غير مثبتة | فعّل `.venv` ثم `python -m pip install -r requirements.txt` |
| `HTTP connection failed ... ConnectError` | الخادم غير مشغّل | شغّل `python http\server.py` أولًا |
| `address already in use` | المنفذ 8000 مشغول | `$env:MCP_HTTP_PORT="8123"` للخادم والعميل |
| `npx was not found` | Node.js غير مثبت | ثبّت Node.js LTS من nodejs.org |
| Context7 بطيء في أول تشغيل | npx ينزّل الحزمة | انتظر قليلًا ثم أعد المحاولة |
| `401` / `Unauthorized` من Context7 | مفتاح خاطئ أو منتهٍ | أنشئ مفتاحًا جديدًا وضعه في `.env` |
| `429` / rate limit | استخدام مكثف بدون مفتاح | انتظر دقيقة أو أضف `CONTEXT7_API_KEY` |
| رموز غريبة في الطرفية | ترميز Windows | الكود يعيد ضبط المخرجات إلى UTF-8 تلقائيًا |
| `ExceptionGroup(...)` | خطأ داخل anyio task group | ابحث عن الرسالة الداخلية (مثل `Connection closed`) |
| لا تظهر أدوات | الخادم لم يبدأ أو فشل | افحص سجل الخادم في طرفيته |

---

## 12. ملاحظات الأمان

- لا مفاتيح أو أسرار داخل الكود؛ التكوين في `.env` المستبعد من Git.
- `.env.example` يحتوي على أسماء المتغيرات فقط.
- خادم HTTP يستمع على `127.0.0.1` فقط ويرفض أي عنوان آخر.
- لا تنفيذ أوامر shell من مدخلات المستخدم؛ الأدوات دوال محددة.
- لا قواعد بيانات إنتاجية ولا واجهة عامة.
- Context7 خدمة خارجية: الاستعلامات ترسل إلى Context7، فلا تضع فيها أسرارًا.

---

## 13. ما تعلمناه في كل وحدة

- **STDIO:** النقل قناة بروتوكول داخل عملية فرعية؛ إدارة الجلسة والعملية
  جزء من الكود الصحيح؛ stdout للبروتوكول فقط.
- **HTTP:** Streamable HTTP هو النقل الحديث بنقطة `/mcp` وجلسات؛ الخادم
  والعميل عمليتان مستقلتان؛ الإغلاق النظيف مهم.
- **Context7:** نفس دورة MCP تعمل مع خادم حقيقي خارجي؛ النقل قابل للتبديل
  دون تغيير منطق اكتشاف الأدوات واستدعائها؛ الوثائق الحديثة تُجلب عبر أدوات
  لا عبر ذاكرة النموذج.

---

## 14. مراجع

- MCP Specification: <https://modelcontextprotocol.io>
- MCP Python SDK Documentation: <https://py.sdk.modelcontextprotocol.io>
- Context7 documentation: <https://context7.com/docs/resources/all-clients>
- Context7 repository: <https://github.com/upstash/context7>
- Node.js: <https://nodejs.org>

---

## 15. الترخيص

مشروع تعليمي. أسماء المكتبات والخدمات ملك لأصحابها.
