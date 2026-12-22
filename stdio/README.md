# الوحدة الأولى: STDIO Transport

## ماذا نفعل؟

نبني **MCP client** غير متزامن يتصل بخادم MCP عبر **STDIO**، ثم:

1. يشغّل الخادم كـ **subprocess** منفصل.
2. ينشئ اتصال STDIO عبر stdin/stdout.
3. يهيّئ الجلسة باستخدام `initialize()`.
4. يكتشف الأدوات باستخدام `list_tools()`.
5. يعرض اسم ووصف كل أداة.
6. ينفّذ أدوات باستخدام `call_tool()`.
7. يعالج الأخطاء (أداة غير موجودة، وسائط غير صالحة، فشل اتصال).
8. يغلق الجلسة والعملية الفرعية بشكل نظيف.

## لماذا؟

لأن STDIO هو أبسط Transport في MCP، وهو الطريقة التي تستخدمها أغلب تطبيقات
الـ desktop والـ CLI للاتصال بخوادم MCP المحلية. المهم هنا أن نفهم أن STDIO
هو **قناة اتصال بروتوكول** وليس مجرد "تشغيل أمر في الطرفية".

## الملفات

| الملف | الدور |
|---|---|
| `client.py` | عميل MCP غير متزامن |
| `server.py` | خادم MCP تعليمي محلي صغير، يُشغَّل كعملية فرعية |

> `server.py` ليس محاكاة لـ Context7. إنه خادم تعليمي مستقل خاص بهذه الوحدة.

## كيف يعمل داخليًا؟

1. `StdioServerParameters` تحدد الأمر والوسائط والبيئة (مثل
   `python stdio/server.py`).
2. `stdio_client(...)` تشغّل العملية وتعيد قناتَي القراءة والكتابة
   (`read_stream`, `write_stream`).
3. `ClientSession` تغلّف هاتين القناتين وتتكلم JSON-RPC 2.0 مع الخادم.
4. `await session.initialize()` تتفاوض على إصدار البروتوكول والقدرات.
5. `await session.list_tools()` تعيد قائمة الأدوات التي يعرضها الخادم.
6. `await session.call_tool(name, arguments)` ترسل الطلب وتنتظر النتيجة.
7. الخروج من الكتل `async with` يغلق الجلسة ثم ينهي العملية الفرعية.

**قاعدة مهمة:** خادم STDIO يجب ألا يطبع أي شيء على stdout غير رسائل
البروتوكول. استخدم stderr للسجلات.

## التشغيل

من جذر المشروع، مع تفعيل الـ venv:

```powershell
python stdio\client.py
```

## المخرجات المتوقعة (مختصرة من التشغيل الفعلي)

```text
MCP STDIO Transport Lab
...
--- 1) Initialize the MCP session ---
Server: MCP STDIO Demo Server 1.0.0
Negotiated protocol version: 2025-11-25

--- 2) Discover tools with list_tools() ---
Discovered 3 tool(s):
  1. echo
  2. add_numbers
  3. get_server_info

--- 3) Call a tool with call_tool(): add_numbers ---
12.0

--- 4) Call a tool with call_tool(): echo ---
Hello from STDIO

--- 5) Ask for a tool that does not exist (expected error) ---
[TOOL ERROR]
Unknown tool: does_not_exist
Handled as expected: the server reported a tool error.

--- 6) Send invalid arguments (expected error) ---
[TOOL ERROR]
Error executing tool echo
Handled as expected: argument validation rejected the call.

Session closed and server subprocess stopped.
```

## شرح أجزاء الكود المهمة

```python
async with stdio_client(server_params) as (read_stream, write_stream):
    async with ClientSession(read_stream, write_stream) as session:
        init_result = await session.initialize()
        tools_result = await session.list_tools()
        result = await session.call_tool("add_numbers", {"a": 7, "b": 5})
```

- `async with`: **async context manager** يضمن التنظيف حتى عند حدوث خطأ.
- `await`: يوقف هذه الدالة فقط حتى تنتهي عملية الإدخال/الإخراج، دون تجميد البرنامج.
- `asyncio.run(main())`: ينشئ event loop ويشغل البرنامج غير المتزامن ثم يغلقه.

## معالجة الأخطاء

- فشل تشغيل الخادم: يُلتقط في `main()` ويُعرض برسالة مفهومة مع رمز خروج `1`.
- أداة غير موجودة: في SDK 2.x يعيد الخادم نتيجة بـ `is_error=True`
  (وقد يرفع SDK استثناءً في إصدارات أخرى، لذلك نعالج الحالتين).
- وسائط غير صالحة: يرفضها الخادم عبر الـ schema ويُعاد الخطأ للعميل.

## تحقق سريع

- يجب أن ينتهي التشغيل برمز خروج `0`:
  `python stdio\client.py; $LASTEXITCODE`
- إذا كان الخادم مفقودًا، يجب أن ينتهي برمز `1` مع رسالة واضحة.
