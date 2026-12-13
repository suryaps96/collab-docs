import uuid
from django.utils.dateparse import parse_datetime
from rest_framework.exceptions import ValidationError

def validate_uuid(value, field=None):
    try:
        valid_uuid = uuid.UUID(str(value))
        return valid_uuid
    except (ValueError, TypeError, AttributeError):
        label = field or 'value'
        raise ValidationError(f"Invalid UUID format for '{label}'.")
def validate_datetime(value, field=None):
    label = field or 'value'
    try:
        parsed_datetime = parse_datetime(value)
        if parsed_datetime is None:
            raise ValueError("Invalid datetime format.")
        return parsed_datetime
    except (ValueError, TypeError):
        raise ValidationError(f"Invalid datetime format for '{label}'.")