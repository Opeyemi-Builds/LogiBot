import sys
from pathlib import Path

SERVER_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SERVER_ROOT))

from tools.gmail_tool import search_emails

print(search_emails("is:unread", max_results=10))
