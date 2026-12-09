import logging
import time
from functools import wraps
from pathlib import Path
from typing import Any, Callable

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "app.log"

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def get_logger(name: str) -> logging.Logger:
    """
    מחזירה logger עם שם (למשל "products").
    כל הודעה נכתבת גם לקובץ logs/app.log וגם לטרמינל.
    """
    logger = logging.getLogger(name)

    if logger.handlers:  # כבר הוגדר - לא מוסיפים שוב (אחרת כל הודעה תודפס פעמיים)
        return logger

    LOG_DIR.mkdir(exist_ok=True)
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(LOG_FORMAT, DATE_FORMAT)

    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.propagate = False
    return logger


def log_execution_time(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator שמודד כמה זמן לקחה פונקציה וכותב את זה ללוג."""
    perf_logger = get_logger("performance")

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000
            perf_logger.info(f"{func.__name__} took {elapsed_ms:.2f} ms")

    return wrapper