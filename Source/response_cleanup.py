"""Remove only explicit response wrappers from model-generated text."""
import re

_PREFIX = re.compile(r"(?i)^here is the (?:prompt|translation):[ \t]*(?:\r?\n[ \t]*)?")
_SHOT = re.compile(r"^(\[Shot\s+\d+\][ \t]*)", re.I)

def strip_response_preamble(text, *, shot=False):
    if not isinstance(text, str):
        return text
    leading = len(text) - len(text.lstrip())
    head, body = text[:leading], text[leading:]
    marker = _SHOT.match(body) if shot else None
    if marker:
        head += marker.group(0)
        body = body[marker.end():]
    match = _PREFIX.match(body)
    if not match:
        return text
    remainder = body[match.end():]
    if not remainder.strip():
        return ''
    return head + remainder
