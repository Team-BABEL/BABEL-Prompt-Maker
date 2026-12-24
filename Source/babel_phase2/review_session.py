"""Versioned review sessions. Integrity means consistency, not authenticity."""
import json
import os
from pathlib import Path
import tempfile
from .semantic_review import create_review, view_review, revise_shot, approve_review

SCHEMA_VERSION = 1
class ReviewSessionError(ValueError): pass


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def _keys(value, required, optional=()):
    if not isinstance(value, dict) or not set(required) <= set(value) or set(value) - set(required) - set(optional):
        raise ReviewSessionError('invalid or missing session fields')


def _snapshot(view):
    return {k:view[k] for k in ('generator_id','profile_id','model_version','prompt','semantic_review','requires_user_approval','review_shots','review_history')}


def _payload(profile_root, review):
    view = view_review(profile_root, review)
    original = json.loads(review.original_json)
    required = ('semantic_review','translation_response','fields','prompt','timeline')
    original = {k:original[k] for k in required}
    original['fields'] = {k:original['fields'][k] for k in ('overall_soundscape','non_diegetic_music')}
    original['translation_response'] = {k:original['translation_response'][k] for k in ('text','finish_reason')}
    # Preserve the original request when it existed; server state is never saved.
    full = json.loads(review.original_json)
    for key in ('translation_request','timeline_mode','timeline_references','timeline_duration','timeline_context'):
        if key in full: original[key] = full[key]
    return {'schema_version':SCHEMA_VERSION, 'source':review.source, 'original_generation':original, 'snapshot':_snapshot(view)}


def _restore(profile_root, data):
    _keys(data, ('schema_version','source','original_generation','snapshot'))
    if type(data['schema_version']) is not int or data['schema_version'] != SCHEMA_VERSION:
        raise ReviewSessionError('unsupported schema version')
    if not isinstance(data['source'], str): raise ReviewSessionError('invalid source')
    original = data['original_generation']; snapshot = data['snapshot']
    _keys(original, ('semantic_review','translation_response','fields','prompt','timeline'), ('translation_request','timeline_mode','timeline_references','timeline_duration','timeline_context'))
    _keys(original['fields'], ('overall_soundscape','non_diegetic_music'))
    _keys(original['translation_response'], ('text','finish_reason'))
    _keys(snapshot, ('generator_id','profile_id','model_version','prompt','semantic_review','requires_user_approval','review_shots','review_history'))
    if not isinstance(snapshot['review_history'], list): raise ReviewSessionError('invalid review history')
    if type(snapshot['requires_user_approval']) is not bool: raise ReviewSessionError('invalid approval flag')
    try:
        review = create_review(profile_root, data['source'], original)
        for event in snapshot['review_history']:
            _keys(event, ('action','shot_id','before','after'))
            if event['action'] == 'revise':
                shot_id = event['shot_id']
                if type(shot_id) is not int or not 1 <= shot_id <= len(review.shots): raise ReviewSessionError('invalid history shot id')
                if event['before'] != review.shots[shot_id-1].english: raise ReviewSessionError('history does not match earlier description')
                review = revise_shot(profile_root, review, shot_id, event['after'])
            elif event['action'] == 'approve':
                if any(event[k] is not None for k in ('shot_id','before','after')): raise ReviewSessionError('invalid approval event')
                review = approve_review(profile_root, review)
            else: raise ReviewSessionError('invalid history action')
        actual = _snapshot(view_review(profile_root, review))
        if _canonical(actual) != _canonical(snapshot): raise ReviewSessionError('session snapshot does not match verified history')
        return review
    except ReviewSessionError: raise
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise ReviewSessionError('invalid review session: '+str(exc)) from exc


def save_review(path, profile_root, review):
    """Validate, write beside target, flush and replace only after success."""
    temp = None
    try:
        data = _payload(profile_root, review)
        restored = _restore(profile_root, data)
        if _canonical(_snapshot(view_review(profile_root, restored))) != _canonical(_snapshot(view_review(profile_root, review))):
            raise ReviewSessionError('review failed round-trip validation')
        text = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n'
        dest = Path(path)
        fd, temp = tempfile.mkstemp(prefix='.'+dest.name+'.', suffix='.tmp', dir=str(dest.parent))
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text); f.flush(); os.fsync(f.fileno())
        os.replace(temp, dest); temp = None
    except ReviewSessionError: raise
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise ReviewSessionError('cannot save review: '+str(exc)) from exc
    finally:
        if temp is not None:
            try: os.unlink(temp)
            except OSError: pass


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result: raise ReviewSessionError('duplicate JSON key')
        result[key] = value
    return result


def load_review(path, profile_root):
    """Load only after schema, history and rebuilt H3 output agree."""
    try:
        with Path(path).open('r', encoding='utf-8') as f:
            data = json.load(f, object_pairs_hook=_unique, parse_constant=lambda _: (_ for _ in ()).throw(ReviewSessionError('non-finite JSON number')))
        return _restore(profile_root, data)
    except ReviewSessionError: raise
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        raise ReviewSessionError('cannot load review: '+str(exc)) from exc



