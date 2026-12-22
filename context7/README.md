# الوحدة الثالثة: Context7 MCP Server

## ماذا نفعل؟

نتصل بخادم **Context7 MCP** الحقيقي، نكتشف أدواته، ثم نجلب وثائق حديثة
لمكتبات حقيقية:

- **Angular**
- **ASP.NET Core**
- **FastMCP**

نفعل ذلك عبر النقلين الرسميين المدعومين:

| الملف | النقل | كيفية الوصول |
|---|---|---|
| `client_stdio.py` | STDIO | `npx -y @upstash/context7-mcp` |
| `client_http.py` | Streamable HTTP | `https://mcp.context7.com/mcp` |

## لماذا؟

لأن Context7 يحل مشكلة عملية: معلومات النموذج قد تكون قديمة، بينما Context7
يجلب الوثائق الحالية من المصدر. وهو مثال حقيقي على "existing MCP server"
بدل خادم تعليمي محلي.

## ما هو Context7؟

خدمة توفر وثائق وأمثلة كود محدثة للمكتبات عبر MCP. أداتان أساسيتان:

| الأداة | المدخلات | الناتج |
|---|---|---|
| `resolve-library-id` | `libraryName`, `query` | معرّفات مكتبات مثل `/angular/angular` |
| `query-docs` | `libraryId`, `query`, واختياريًا `language` و`version` | مقتطفات وثائق وأمثلة كود |

## مفتاح API

- اختياري لكنه **موصى به** لرفع حدود الاستخدام.
- أنشئ مفتاحًا مجانيًا من: <https://context7.com/dashboard>
- STDIO: يُمرَّر عبر متغير البيئة `CONTEXT7_API_KEY` إلى العملية الفرعية.
- HTTP: يُرسل كترويسة `Authorization: Bearer <KEY>`.
- لا يُكتب المفتاح أبدًا داخل الكود، ولا يُطبع في المخرجات.
- `.env` مستبعد من Git، و`.env.example` يحتوي على اسم المتغير فقط.

## التشغيل

من جذر المشروع:

```powershell
# اختياري: انسخ ملف الإعدادات واملأ المفتاح
Copy-Item .env.example .env

# عبر STDIO (يتطلب Node.js و npx)
python context7\client_stdio.py

# عبر HTTP
python context7\client_http.py
```

أو اضبط المفتاح مؤقتًا في الطرفية:

```powershell
$env:CONTEXT7_API_KEY = "ctx7sk-..."
python context7\client_http.py
```

## المخرجات المتوقعة (مختصرة من التشغيل الفعلي)

```text
Context7 MCP Lab - Streamable HTTP transport
CONTEXT7_API_KEY is not set: trying anonymous access (lower limits).
Endpoint: https://mcp.context7.com/mcp
Transport: Streamable HTTP
Connected to Context7: Context7 4.9.16

--- 1) Discover Context7 tools with list_tools() ---
Discovered 2 tool(s):
  1. resolve-library-id
  2. query-docs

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

## كيف يعمل داخليًا؟

1. `stdio_client` أو `streamable_http_client` يفتح قناة MCP.
2. `ClientSession.initialize()` يتفاوض مع Context7.
3. `list_tools()` يعيد `resolve-library-id` و`query-docs`.
4. لكل مكتبة:
   - نستدعي `resolve-library-id` ونستخرج السطر
     `Context7-compatible library ID: ...` من النص.
   - نستدعي `query-docs` بالمعرّف والسؤال.
5. نطبع مقتطفًا مقروءًا (الحد الافتراضي 3500 حرف لكل مكتبة،
   يمكن تغييره بـ `--max-chars` أو `CONTEXT7_MAX_CHARS`).

المنطق المشترك بين النقلين موجود في `common.py`.

## معالجة الأخطاء

- **مكتبة غير موجودة:** لا يُعثر على library ID → رسالة واضحة ومتابعة الباقي.
- **خطأ API أو مفتاح غير صالح:** تُطبع رسالة الخادم مع تلميح للتحقق من
  `CONTEXT7_API_KEY` (اختُبر هذا المسار بمفتاح غير صالح).
- **429 rate limit:** تلميح للانتظار أو استخدام مفتاح API.
- **فشل اتصال:** يُلتقط ويُعرض برسالة مفهومة، ورمز خروج غير صفري.

## ملاحظة صدق حول التحقق

تم في 2026-12-22 اختبار النقلين فعليًا:

- الوصول المجهول (بدون مفتاح API): نجح جلب الوثائق للمكتبات الثلاث.
- مفتاح API صالح: نجح عبر HTTP وSTDIO.
- مفتاح API غير صالح: عولج برسالة الخادم والتلميح.

الخادم هو Context7 الحقيقي وليس محاكاة. لاحظ أن إصدار الخادم يتحدث تلقائيًا
(لوحظ 4.9.15 ثم 4.9.16 في نفس اليوم).
