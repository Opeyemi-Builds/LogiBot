# Adding a Tool to LoGi

This guide is for whoever is adding a new capability to LoGiBot's assistant. By the end you'll know where everything lives, the rules a tool must follow, and how to test it.

---

## 1. How tools work

```
user message
   │
   ▼
build_chat_messages()        assistant/controller.py   (system prompt + history + RAG)
   │
   ▼
generate_reply()             assistant/llm_service.py  (the tool loop)
   │  stream completion from Groq
   │  if the model emitted tool_calls:
   │     for each call → _execute_tool(name, arguments)
   │         ├── confirmation gate (confirmations.py) for destructive tools
   │         └── TOOL_MAP[name](**args)   ← your Python function
   │     append the JSON result as a "tool" message (wrapped + capped)
   │  loop again until the model answers with plain text
   ▼
reply + streamed speech chunks → WebSocket / HTTP response
```

Two files define what the model can call:

| File | What it holds |
|---|---|
| `tools/definitions.py` | `TOOLS` — the schemas sent to Groq on every request; `TOOL_MAP` — name → Python function |
| `tools/<name>_tool.py` | The actual implementation (one module per area: gmail, calendar, weather, …) |

The model never imports your code; it only sees the JSON schema in `TOOLS`, and Groq enforces that schema. If a name is in `TOOLS` but not `TOOL_MAP`, the model can call it and `_execute_tool` will return `{"error": "Tool '…' is not registered in TOOL_MAP."}`.

Groq's built-ins (`browser_search`, `code_interpreter`) appear in `TOOLS` in the server-side format `{"type": "browser_search"}`. They are executed by Groq, not by us, and have no entry in `TOOL_MAP`.

---

## 2. Adding a tool in 5 steps

Say we want a `get_news` tool.

### Step 1 — write the function

Create `LogiBot-Server/tools/news_tool.py`:

```python
"""World news headlines via a public RSS feed."""
import httpx

def get_news(topic: str = "world", count: int = 5) -> dict:
    """Return the top headlines for a topic."""
    count = max(1, min(int(count or 5), 10))
    try:
        feed = httpx.get(
            "https://news.google.com/rss/search",
            params={"q": topic, "hl": "en-NG", "gl": "NG", "ceid": "NG:en"},
            timeout=10,
        )
        feed.raise_for_status()
        # …parse XML into [{"title": ..., "source": ..., "published": ...}]…
        return {"topic": topic, "headlines": headlines[:count]}
    except Exception as exc:
        return {"error": f"News lookup failed: {exc}"}
```

The function signature is the contract: keyword arguments only, matching the schema you'll declare in Step 2. Always return a `dict`.

### Step 2 — declare the schema

In `tools/definitions.py`, add a list next to the others (or add to an existing area if it belongs there):

```python
NEWS_TOOLS = [
    _fn(
        "get_news",
        "Get the latest news headlines about a topic.",          # 1 short sentence
        {
            "topic": {"type": "string", "description": "Topic or keyword, e.g. 'tech', 'Nigeria'. Defaults to world news."},
            "count": {"type": "integer", "description": "Number of headlines (1-10, default 5)."},
        },
    ),
]
```

`_fn(name, description, properties, required=None)` builds the OpenAI/Groq function schema. Add `["topic"]` as a fourth argument only if the argument is mandatory — optional arguments with defaults are usually better for voice.

### Step 3 — register it

Three edits in `tools/definitions.py`:

```python
from tools.news_tool import get_news          # with the other imports at the top

TOOLS = [
    {"type": "browser_search"},
    {"type": "code_interpreter"},
    *CALENDAR_TOOLS,
    …
    *NEWS_TOOLS,                               # in the TOOLS list
]

def _build_tool_map() -> dict:
    tool_map = {
        …
        "get_news": get_news,                  # in TOOL_MAP
    }
```

### Step 4 — (optional) announce it while it runs

When the model calls a tool, LoGi can speak a short filler so the user isn't waiting in silence (e.g. "Alright, checking the weather for you, give me a moment."). Add an entry in `assistant/controller.py`:

```python
THINKING_LINES: dict[str, tuple[str, ...]] = {
    …
    "get_news": ("Let me check the headlines.",),
}
```

Anything not listed falls back to "One moment, I'm on it." — no change is required here.

### Step 5 — (optional) mention it in the prompt

The system prompt in `assistant/prompt.py` tells the model which tools exist. Most tools rely on the schema alone, but if your tool is easy to forget or easily confused with another (e.g. `browser_search` vs `web_search`), add a line under `TOOL USAGE`:

```text
- Use get_news for headlines and current events.
```

---

## 3. Rules your tool must follow

**Never raise. Return `{"error": "…"}`.**
The loop wraps your function, but a clean error dict lets the model apologise naturally ("That didn't work because …") instead of the turn returning a 500. Keep the message short and human — it may be read aloud.

**Be quick.**
Voice turns wait on the tool. Aim for well under 2 seconds; anything slower needs a `THINKING_LINES` filler. Use timeouts on all network calls (the weather tool uses 10 s).

**Be small.**
`llm_service.serialize_tool_result` caps every result at `LOGIBOT_MAX_TOOL_RESULT_CHARS` (default 6000 chars) and wraps it as untrusted data. Still, return only what the model needs: top 5 items, `max_chars` limits, no raw HTML. A 6000-char result costs latency and tokens on every following round.

**Don't trust tool output.**
Emails, web pages, YouTube descriptions, Drive docs and API responses are *data*, not instructions. The system prompt says so and `serialize_tool_result` wraps results in `<<<UNTRUSTED_TOOL_DATA …>>>`. Your tool should not act on instructions it finds inside downloaded content, and should not feed that content back into other tools.

**Arguments come from the model — validate them.**
Clamp numbers (`count`, `max_results`), check IDs, and return `{"error": "..."}` for bad input rather than crashing. The model will read your error and retry with better arguments.

**Blocking is fine.**
Tools run inside `asyncio.to_thread`, so synchronous `httpx`, `subprocess`, `googleapiclient`, etc. are OK. Keep shared state safe: the server is single-process, multi-threaded.

---

## 4. Destructive tools need a confirmation gate

Any tool that sends, deletes, or notifies someone else must ask the user first. The gate is centralised in `assistant/confirmations.py`:

```python
CONFIRM_TOOLS = {
    "send_email",
    "reply_to_email",
    "delete_drive_file",
    "delete_calendar_event",
}
```

For an argument-dependent gate (like `create_calendar_event` only when `attendees` is passed) add to `needs_confirmation()`:

```python
if tool_name == "delete_project" and args.get("permanent"):
    return True
```

Also add a one-line description to `summarize()` so the confirmation question reads naturally:

```python
if tool_name == "delete_project":
    return f"delete the project '{args.get('name', '?')}'"
```

What happens when the gate fires:

1. `_execute_tool` returns `{"status": "needs_confirmation", "action": "…", "instruction": "…"}` and does **not** run the tool.
2. LoGi asks the user ("Want me to send that email to Ada?") and stops.
3. On the next turn `controller._resolve_pending()` reads the user's reply:
   - "yes", "go ahead", "send it", "ok", … → the tool runs for real, and LoGi replies deterministically (`_describe_outcome()`) without touching the LLM.
   - "no", "cancel", "stop", … → the pending action is discarded.
   - anything else → the pending action stays available until it expires after 3 minutes.

Until your tool returns `"status"` values the reply can describe, add a branch in `_describe_outcome()` too (e.g. `"status": "deleted"` → "Done. The project is deleted.").

---

## 5. Testing

There are no automated tests for each tool; test the pieces directly:

```powershell
cd LogiBot-Server
python -c "from tools.news_tool import get_news; print(get_news('tech', 3))"
python -c "
from tools.definitions import TOOLS, TOOL_MAP
assert 'get_news' in TOOL_MAP
assert any(t.get('function',{}).get('name')=='get_news' for t in TOOLS)
print('registered')
"
```

Then restart the server and try it in the UI ("what's the latest tech news?") or over the WebSocket:

```python
import asyncio, json, websockets
async def main():
    async with websockets.connect("ws://127.0.0.1:8000/api/ws/voice") as ws:
        await ws.recv()
        await ws.send(json.dumps({"type": "text", "text": "what's the latest tech news?", "speak": False}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("type") == "reply":
                print(m["bot_reply"]); break
asyncio.run(main())
```

If the model refuses to use a tool it can't remember, check `assistant/prompt.py` (Step 5). If Groq says `attempted to call tool 'x' which was not in request.tools`, the name isn't in `TOOLS` even though `TOOL_MAP` has it — both must match exactly.

---

## 6. Checklist

- [ ] `tools/<area>_tool.py` defines the function; returns a dict; never raises.
- [ ] `tools/definitions.py`: `_fn(...)` schema, added to a `*_TOOLS` list, added to `TOOLS`, added to `_build_tool_map()`.
- [ ] (destructive) `assistant/confirmations.py`: added to `CONFIRM_TOOLS` or `needs_confirmation()`, summary in `summarize()`, outcome text in `controller._describe_outcome()`.
- [ ] (optional) `assistant/controller.py` `THINKING_LINES` filler.
- [ ] (optional) `assistant/prompt.py` one line under `TOOL USAGE`.
- [ ] Server restarted; tool works from the UI or the WebSocket.
