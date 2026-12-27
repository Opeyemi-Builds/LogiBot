"""Desktop control tools for Windows (the machine LogiBot runs on)."""
import os
import platform
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from core.config import SERVER_DIR

SCREENSHOT_DIR = SERVER_DIR / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


def open_app(app_name: str) -> dict:
    """Launch an installed application by name (e.g. 'notepad', 'chrome', 'code')."""
    app_name = (app_name or "").strip()
    if not app_name:
        return {"error": "No app name provided."}

    # Common friendly names -> executables on Windows.
    alias = {
        "browser": "msedge",
        "chrome": "chrome",
        "edge": "msedge",
        "vscode": "code",
        "vs code": "code",
        "code": "code",
        "notepad": "notepad",
        "calculator": "calc",
        "explorer": "explorer",
        "file explorer": "explorer",
        "terminal": "wt",
        "cmd": "cmd",
        "powershell": "powershell",
        "spotify": "spotify",
        "whatsapp": "whatsapp",
    }
    exe = alias.get(app_name.lower(), app_name)
    try:
        if os.name == "nt":
            subprocess.Popen(["cmd", "/c", "start", "", exe], shell=False)
        else:
            subprocess.Popen([exe])
        return {"status": "launched", "app": app_name}
    except Exception as exc:
        return {"error": f"Could not open '{app_name}': {exc}"}


def open_browser(url: str = "", id: int | None = None, cursor: int | None = None) -> dict:
    """Open a URL (or a blank browser window) in the default browser."""
    url = (url or "").strip()
    if not url:
        return open_app("browser")
    if "://" not in url:
        url = "https://" + url
    try:
        if os.name == "nt":
            subprocess.Popen(["cmd", "/c", "start", "", url], shell=False)
        else:
            import webbrowser
            webbrowser.open(url)
        return {"status": "opened", "url": url}
    except Exception as exc:
        return {"error": f"Could not open browser: {exc}"}


def run_command(command: str, timeout: int = 60) -> dict:
    """Run a shell command and return its output. Use with care."""
    if not command or not command.strip():
        return {"error": "Empty command."}
    try:
        proc = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=max(1, min(timeout, 300)),
        )
        return {
            "exit_code": proc.returncode,
            "stdout": proc.stdout[-4000:],
            "stderr": proc.stderr[-2000:],
        }
    except subprocess.TimeoutExpired:
        return {"error": "Command timed out."}
    except Exception as exc:
        return {"error": f"Command failed: {exc}"}


def take_screenshot() -> dict:
    """Capture the screen and return the saved file path."""
    filename = SCREENSHOT_DIR / f"screen_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.png"
    try:
        from PIL import ImageGrab  # Pillow
        img = ImageGrab.grab()
        img.save(filename)
        return {"status": "captured", "path": str(filename)}
    except Exception as exc:
        return {"error": f"Screenshot failed: {exc}"}


def clipboard_read() -> dict:
    """Read the current text from the clipboard."""
    try:
        if os.name == "nt":
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command", "Get-Clipboard"],
                capture_output=True, text=True, timeout=15,
            )
            return {"content": out.stdout.strip()[:4000]}
        return {"error": "clipboard_read is only implemented on Windows."}
    except Exception as exc:
        return {"error": f"Clipboard read failed: {exc}"}


def clipboard_write(text: str) -> dict:
    """Write text to the clipboard."""
    try:
        if os.name == "nt":
            subprocess.run(
                ["powershell", "-NoProfile", "-Command", f"Set-Clipboard -Value '{text.replace(chr(39), chr(39)*2)}'"],
                capture_output=True, text=True, timeout=15,
            )
            return {"status": "written"}
        return {"error": "clipboard_write is only implemented on Windows."}
    except Exception as exc:
        return {"error": f"Clipboard write failed: {exc}"}


def list_files(directory: str = "~") -> dict:
    """List files in a directory (default: the user's home folder)."""
    try:
        path = Path(os.path.expanduser(directory)).resolve()
        if not path.exists() or not path.is_dir():
            return {"error": f"Directory not found: {directory}"}
        items = []
        for entry in sorted(path.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))[:100]:
            try:
                size = entry.stat().st_size if entry.is_file() else None
            except OSError:
                size = None
            items.append({"name": entry.name, "is_dir": entry.is_dir(), "size": size})
        return {"path": str(path), "count": len(items), "items": items}
    except Exception as exc:
        return {"error": f"Failed to list files: {exc}"}


def system_info() -> dict:
    return {
        "os": platform.platform(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "cwd": os.getcwd(),
        "disk_free_gb": round(shutil.disk_usage(os.getcwd()).free / (1024 ** 3), 1),
    }
