from datetime import datetime, timedelta

def get_current_time() -> str:
    return datetime.now().strftime("%B %d, %Y %I:%M %p")

if __name__ == "__main__":
    print(get_current_time())