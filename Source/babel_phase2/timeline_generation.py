"""Experimental H3 timeline translation using an already running server."""
import json
import re
from .engine import InputError, ValidationError, load_profile, ensure_compatible
from response_cleanup import strip_response_preamble
from .timeline import parse
from .timeline_adapter import assemble_timeline

_TIME = re.compile(r'(?i)(?:\b(?:seconds?|secs?|minutes?|hours?)\b|초|\d+(?:\.\d+)?\s*s\b|\d+(?:\.\d+)?\s*(?:[-–~～]|\bto\b)\s*\d+(?:\.\d+)?|\b(?:at|after|before|for)\s+\d+\b|\d{1,2}:\d{2})')

def generate_timeline(server, profile_root, korean_shots, soundscape, music, mode="T2VA", references=None, duration=None, context_ko=""):
    """Use caller-owned server; return an experimental result requiring semantic review."""
    ensure_compatible(server,'minimax_h3')
    if not all(isinstance(x, str) for x in (korean_shots, soundscape, music)):
        raise InputError('timeline input and audio fields must be text')
    if not soundscape.strip() or not music.strip():
        raise InputError('explicit soundscape and music fields required')
    try:
        shots = parse(korean_shots)
    except ValueError as exc:
        raise InputError('invalid experimental timeline: ' + str(exc)) from exc
    system = load_profile(profile_root, 'minimax_h3')['system']
    user = ('Translate each Korean description into English without adding content. '
            'Return only a JSON array of strings in the same order; no timestamps, '
            'shot labels, or field names. Korean descriptions: ' +
            json.dumps([s['description_ko'] for s in shots], ensure_ascii=False))
    if context_ko:
        if not isinstance(context_ko,str):raise InputError('영상 배경 입력이 잘못되었습니다.')
        user += '\n공통 장면 지시 (장면의 의미를 보존): '+context_ko
    response = server.chat(system, user)
    if not isinstance(response, dict) or response.get('finish_reason') != 'stop':
        raise ValidationError('missing or incomplete translation response')
    try:
        values = json.loads(response.get('text', ''))
    except (ValueError, TypeError) as exc:
        raise ValidationError('translation response must be a JSON array') from exc
    if not isinstance(values, list) or len(values) != len(shots):
        raise ValidationError('translation count mismatch')
    values = [strip_response_preamble(x) for x in values]
    if any(not isinstance(x, str) or not x.strip() or re.search(r'[가-힣]', x) or _TIME.search(x) for x in values):
        raise ValidationError('invalid translation or time information')
    try:
        result = assemble_timeline(profile_root, korean_shots, values, soundscape, music, mode, references, duration, context_ko)
    except InputError as exc:
        raise ValidationError('invalid translated descriptions: ' + str(exc)) from exc
    result['translation_response'] = response
    result['translation_request'] = {'system': system, 'user': user}
    return result

