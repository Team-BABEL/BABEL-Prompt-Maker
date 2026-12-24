"""Manage only a leading run of standalone PONY score tags."""
import re

_TAG = re.compile(r'(?i)[ \t]*(score_\d+(?:_up)?)[ \t]*(?:,|(?=\r?\n|\Z))')


def split_prefix(text):
    tags = []
    pos = 0
    while (match := _TAG.match(text, pos)):
        token = match.group(1)
        if token.lower() not in {item.lower() for item in tags}:
            tags.append(token)
        pos = match.end()
    return tags, text[pos:].lstrip() if tags else text


def assemble(prompt, source, selected, default):
    requested, _ = split_prefix(source)
    emitted, body = split_prefix(prompt)
    if not body.strip():
        from .engine import ValidationError
        raise ValidationError('PONY score 태그 뒤에 장면 설명이 없습니다.')
    # A user's ordered score list wins, even if it is only part of the default.
    # Preserve nonstandard emitted scores rather than stripping custom tokens.
    canonical = default.split(', ')
    tags = requested or (emitted if any(t.lower() not in canonical for t in emitted) else canonical)
    present = {part.strip().casefold() for part in body.split(',')}
    extra = [t for t in selected if t.casefold() not in present]
    return ', '.join([*tags, *extra, body])

