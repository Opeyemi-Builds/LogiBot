"""Web search and page reading helpers.

Search backend: Bing HTML (no API key). DuckDuckGo now rate-limits scrapers
(HTTP 202 with an empty body), so it is only used as a last resort.
"""
import re
from urllib.parse import unquote

import httpx

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

_BING = "https://www.bing.com/search"
_DDG_LITE = "https://lite.duckduckgo.com/lite/"


def web_search(query: str, max_results: int = 5) -> dict:
    """Search the web and return titles, URLs, and snippets."""
    limit = max(1, min(max_results, 10))
    try:
        results = _bing_search(query, limit)
        if results:
            return {"query": query, "count": len(results), "results": results}
    except Exception:
        pass
    try:
        results = _ddg_lite_search(query, limit)
        if results:
            return {"query": query, "count": len(results), "results": results}
    except Exception:
        pass
    return {"query": query, "count": 0, "results": [], "note": "Search returned no results."}


def _bing_search(query: str, limit: int) -> list[dict]:
    resp = httpx.get(
        _BING, params={"q": query}, headers=HEADERS, timeout=20, follow_redirects=True
    )
    resp.raise_for_status()
    return _parse_bing(resp.text)[:limit]


def _parse_bing(html: str) -> list[dict]:
    """Parse Bing's <li class="b_algo"> result blocks."""
    results = []
    # Each result: <li class="b_algo"...> ... <h2><a href="URL">Title</a></h2> ... <p>Snippet</p>
    blocks = re.split(r'<li class="b_algo"', html)[1:]
    for block in blocks:
        title_m = re.search(r"<h2[^>]*>.*?<a[^>]+href=\"([^\"]+)\"[^>]*>(.*?)</a>", block, re.S)
        if not title_m:
            continue
        snippet_m = re.search(r"<p[^>]*>(.*?)</p>", block, re.S)
        if not snippet_m:
            snippet_m = re.search(r'class="b_caption"[^>]*>(.*?)</div>', block, re.S)
        results.append(
            {
                "title": _strip(title_m.group(2)),
                "url": _decode_url(title_m.group(1)),
                "snippet": _strip(snippet_m.group(1))[:300] if snippet_m else "",
            }
        )
    return results


def _ddg_lite_search(query: str, limit: int) -> list[dict]:
    resp = httpx.get(
        _DDG_LITE, params={"q": query}, headers=HEADERS, timeout=20, follow_redirects=True
    )
    resp.raise_for_status()
    html = resp.text
    links = re.findall(
        r"""<a[^>]+href=["']([^"']+)["'][^>]*class=['"]result-link['"][^>]*>(.*?)</a>""",
        html,
        flags=re.S,
    )
    if not links:
        links = re.findall(
            r"""<a[^>]+class=['"]result-link['"][^>]*href=["']([^"']+)["'][^>]*>(.*?)</a>""",
            html,
            flags=re.S,
        )
    snippets = re.findall(
        r"""<td[^>]*class=['"]result-snippet['"][^>]*>(.*?)</td>""", html, flags=re.S
    )
    results = []
    for i, (href, title) in enumerate(links[:limit]):
        results.append(
            {
                "title": _strip(title),
                "url": _decode_url(href),
                "snippet": _strip(snippets[i])[:300] if i < len(snippets) else "",
            }
        )
    return results


def read_webpage(url: str, max_chars: int = 4000) -> dict:
    """Fetch a URL and return its readable text."""
    try:
        resp = httpx.get(url, headers=HEADERS, timeout=20, follow_redirects=True)
        resp.raise_for_status()
        text = _html_to_text(resp.text)
        return {
            "url": url,
            "title": _extract_title(resp.text),
            "content": text[:max_chars],
            "truncated": len(text) > max_chars,
        }
    except Exception as exc:
        return {"error": f"Could not read page: {exc}"}


def _strip(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()


def _decode_url(href: str) -> str:
    import html as _html
    href = _html.unescape(href)
    # DDG wraps URLs as //duckduckgo.com/l/?uddg=<encoded>
    m = re.search(r"uddg=([^&]+)", href)
    if m:
        return unquote(m.group(1))
    # Bing wraps URLs as bing.com/ck/a?...&u=a1<base64url>
    if "bing.com/ck/a" in href:
        m = re.search(r"[?&]u=a1([^&]+)", href)
        if m:
            raw = m.group(1)
            raw = raw.replace("-", "+").replace("_", "/")
            raw += "=" * (-len(raw) % 4)
            try:
                import base64
                return base64.urlsafe_b64decode(raw).decode("utf-8", errors="ignore")
            except Exception:
                pass
    return href


def _extract_title(html: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", html, flags=re.S | re.I)
    return _strip(m.group(1)) if m else ""


def _html_to_text(html: str) -> str:
    html = re.sub(r"<script.*?</script>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<style.*?</style>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<[^>]+>", " ", html)
    html = re.sub(r"&nbsp;", " ", html)
    html = re.sub(r"&amp;", "&", html)
    html = re.sub(r"&quot;", '"', html)
    html = re.sub(r"&#39;", "'", html)
    return re.sub(r"\s+", " ", html).strip()
