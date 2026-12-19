import phonenumbers
from phonenumbers import PhoneNumberFormat, PhoneNumberType


class InvalidPhone(ValueError):
    """Raised when a phone number cannot be parsed as a valid Indian mobile number."""


_ALLOWED_TYPES = {
    PhoneNumberType.MOBILE,
    PhoneNumberType.FIXED_LINE_OR_MOBILE,
}


def normalize_phone(raw: str) -> str:
    if not isinstance(raw, str):
        raise InvalidPhone("Phone number must be a string.")
    cleaned = raw.strip()
    if not cleaned:
        raise InvalidPhone("Phone number is required.")
    try:
        parsed = phonenumbers.parse(cleaned, "IN")
    except phonenumbers.NumberParseException as exc:
        raise InvalidPhone("Enter a valid phone number.") from exc
    if not phonenumbers.is_valid_number(parsed):
        raise InvalidPhone("Enter a valid phone number.")
    if phonenumbers.number_type(parsed) not in _ALLOWED_TYPES:
        raise InvalidPhone("Enter a valid mobile phone number.")
    return phonenumbers.format_number(parsed, PhoneNumberFormat.E164)
