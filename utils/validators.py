import re

from utils.exceptions import InvalidDataError

# ---------- Regular Expressions ----------
# מייל: חלק לפני ה-@, דומיין, ולפחות סיומת אחת (.com / .co.il)
EMAIL_PATTERN = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")

# טלפון ישראלי: מתחיל ב-0, קידומת של 1-2 ספרות, מקף אופציונלי, ו-7 ספרות
# דוגמאות תקינות: 050-1234567, 0501234567, 02-6543210
PHONE_PATTERN = re.compile(r"^0\d{1,2}-?\d{7}$")


def validate_email(email: str) -> str:
    """בודקת מבנה מייל ומחזירה אותו מנורמל (בלי רווחים, באותיות קטנות)."""
    cleaned = email.strip().lower()
    if not EMAIL_PATTERN.fullmatch(cleaned):
        raise InvalidDataError(f"Invalid email address: '{email}'")
    return cleaned


def validate_phone(phone: str) -> str:
    """בודקת מבנה מספר טלפון ישראלי."""
    cleaned = phone.strip()
    if not PHONE_PATTERN.fullmatch(cleaned):
        raise InvalidDataError(f"Invalid phone number: '{phone}'")
    return cleaned


def validate_not_empty(value: str, field_name: str) -> str:
    """בודקת שטקסט אינו ריק (או מורכב מרווחים בלבד)."""
    cleaned = value.strip()
    if not cleaned:
        raise InvalidDataError(f"{field_name} cannot be empty")
    return cleaned


def validate_non_negative(value: float, field_name: str) -> float:
    """בודקת שמספר אינו שלילי - למחיר, כמות במלאי וכמות מינימלית."""
    if value < 0:
        raise InvalidDataError(f"{field_name} cannot be negative (got {value})")
    return value


def validate_positive_int(value: int, field_name: str) -> int:
    """בודקת שמספר שלם גדול מ-0 - לכמות בהזמנה ולכמות בתנועת מלאי."""
    if value <= 0:
        raise InvalidDataError(f"{field_name} must be greater than 0 (got {value})")
    return value