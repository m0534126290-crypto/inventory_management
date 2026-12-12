from pydantic import BaseModel


class ImportRowError(BaseModel):
    """שורה שדולגה בייבוא, והסיבה."""
    row: int
    reason: str


class ImportResult(BaseModel):
    """סיכום של ייבוא: כמה יובאו, כמה דולגו ולמה."""
    file: str
    imported: int
    skipped: int
    errors: list[ImportRowError]