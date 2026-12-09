import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "inventory.db"


def get_connection() -> sqlite3.Connection:
    """פותחת חיבור חדש למסד הנתונים."""
    DATA_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row           # גישה לעמודות לפי שם: row["name"]
    conn.execute("PRAGMA foreign_keys = ON")  # ב-SQLite ה-Foreign Keys כבויים כברירת מחדל!
    return conn


@contextmanager
def db_transaction() -> Iterator[sqlite3.Connection]:
    """
    Transaction: אם הכל הצליח - commit, אם הייתה שגיאה - rollback.
    כך יצירת הזמנה (כמה טבלאות יחד) תתבצע בשלמותה או לא תתבצע בכלל.
    """
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()