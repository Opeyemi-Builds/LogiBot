from datetime import datetime

def get_current_time() -> str:
    return datetime.now().strftime("%B %d, %Y %I:%M %p")
