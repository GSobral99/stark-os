from datetime import datetime


def now_str() -> str:
    return datetime.now().strftime("%A, %Y-%m-%d %H:%M")


def get_time() -> str:
    """Returns the current local date and time."""
    return now_str()