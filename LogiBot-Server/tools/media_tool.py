"""YouTube search and desktop media control."""
import os
import re
import subprocess
from urllib.parse import quote_plus

import httpx

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) LogiBot/1.0"}


def search_youtube(query: str, max_results: int = 5) -> dict:
    """Search YouTube and return video titles, URLs, and channel names."""
    try:
        url = f"https://www.youtube.com/results?search_query={quote_plus(query)}"
        resp = httpx.get(url, headers=HEADERS, timeout=20, follow_redirects=True)
        resp.raise_for_status()
        html = resp.text

        video_ids = re.findall(r'"videoId":"([\w-]{11})"', html)
        titles = re.findall(r'"title":\{"runs":\[\{"text":"(.*?)"\}\]', html)
        channels = re.findall(r'"ownerText":\{"runs":\[\{"text":"(.*?)"', html)

        seen = set()
        results = []
        for i, vid in enumerate(video_ids):
            if vid in seen:
                continue
            seen.add(vid)
            title = titles[i] if i < len(titles) else ""
            channel = channels[i] if i < len(channels) else ""
            results.append(
                {
                    "title": title.encode().decode("unicode_escape", errors="ignore") if title else "",
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "channel": channel,
                }
            )
            if len(results) >= max(1, min(max_results, 10)):
                break
        return {"query": query, "count": len(results), "results": results}
    except Exception as exc:
        return {"error": f"YouTube search failed: {exc}"}


def media_control(action: str, query: str = "") -> dict:
    """Control desktop media playback.

    action: play_pause | next | previous | stop | volume_up | volume_down | mute
    query: optional - if given with 'play_pause', opens a YouTube search in the browser.
    """
    action = (action or "").lower().strip()

    # Optional: play a specific query on YouTube by opening the results page.
    if query and action in ("play", "play_pause", "play_youtube"):
        import webbrowser
        webbrowser.open(f"https://www.youtube.com/results?search_query={quote_plus(query)}")
        return {"status": "opened", "query": query, "note": "Opened YouTube search in browser."}

    if os.name == "nt":
        return _windows_media(action)
    return {"error": f"media_control is not implemented for OS '{os.name}'."}


def _windows_media(action: str) -> dict:
    """Send Windows media keys or system volume actions."""
    vk_map = {
        "play_pause": "B3",   # VK_MEDIA_PLAY_PAUSE
        "next": "B0",         # VK_MEDIA_NEXT_TRACK
        "previous": "B1",     # VK_MEDIA_PREV_TRACK
        "stop": "B2",         # VK_MEDIA_STOP
    }
    if action in vk_map:
        try:
            import ctypes
            user32 = ctypes.windll.user32
            user32.keybd_event(int(vk_map[action], 16), 0, 0, 0)
            user32.keybd_event(int(vk_map[action], 16), 0, 2, 0)
            return {"status": action}
        except Exception as exc:
            return {"error": f"Media key failed: {exc}"}

    if action in ("volume_up", "volume_down", "mute"):
        # Use the built-in Windows volume keys: A2 = vol up, AE = vol down, AD = mute.
        vol_map = {"volume_up": 0xAF, "volume_down": 0xAE, "mute": 0xAD}
        try:
            import ctypes
            user32 = ctypes.windll.user32
            for _ in range(5 if action != "mute" else 1):
                user32.keybd_event(vol_map[action], 0, 0, 0)
                user32.keybd_event(vol_map[action], 0, 2, 0)
            return {"status": action}
        except Exception as exc:
            return {"error": f"Volume control failed: {exc}"}

    # Fallback: use a PowerShell/SendKeys toggle.
    try:
        subprocess.run(
            ["powershell", "-Command", "(New-Object -ComObject WScript.Shell).SendKeys(' ')"],
            timeout=10,
            capture_output=True,
        )
        return {"status": action}
    except Exception as exc:
        return {"error": f"Media control failed: {exc}"}
