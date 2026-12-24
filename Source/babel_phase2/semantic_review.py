"""Explicit user review for experimental H3 timelines; no semantic inference."""
import json
import re
from dataclasses import dataclass
from .engine import InputError, ValidationError
from .timeline import parse
from .timeline_adapter import assemble_timeline
from .timeline_generation import _TIME
from response_cleanup import strip_response_preamble

@dataclass(frozen=True)
class Shot:
    shot_id: int
    start: float
    end: float
    korean: str
    english: str

@dataclass(frozen=True)
class Event:
    action: str
    shot_id: int | None = None
    before: str | None = None
    after: str | None = None

@dataclass(frozen=True)
class Review:
    source: str
    shots: tuple[Shot, ...]
    soundscape: str
    music: str
    semantic_review: str
    history: tuple[Event, ...]
    original_json: str
    mode: str = "T2VA"
    references_json: str = "[]"
    duration: float | None = None
    context_ko: str = ""


def _check_english(value):
    if not isinstance(value, str) or not value.strip() or re.search(r'[가-힣]', value) or _TIME.search(value):
        raise InputError('shot description must be nonempty English without time information')
    return value


def create_review(profile_root, source, generated):
    if not isinstance(source, str) or not isinstance(generated, dict) or generated.get('semantic_review') != 'required':
        raise InputError('unreviewed generation result and original timeline required')
    try:
        shots = parse(source)
        reply = generated['translation_response']
        if reply.get('finish_reason') != 'stop': raise ValueError('incomplete translation')
        english = json.loads(reply['text'])
        fields = generated['fields']
        soundscape, music = fields['overall_soundscape'], fields['non_diegetic_music']
        if not isinstance(english, list) or len(english) != len(shots): raise ValueError('translation count mismatch')
        english = [_check_english(strip_response_preamble(x)) for x in english]
        mode=generated.get('timeline_mode','T2VA');refs=generated.get('timeline_references',[]);duration=generated.get('timeline_duration');context=generated.get('timeline_context','')
        rebuilt = assemble_timeline(profile_root, source, english, soundscape, music, mode, refs, duration, context)
        if rebuilt['prompt'] != generated['prompt'] or rebuilt['timeline'] != generated['timeline']:
            raise ValueError('result does not match original source and translation')
        frozen = tuple(Shot(i, x['start'], x['end'], x['description_ko'], e) for i, (x, e) in enumerate(zip(shots, english), 1))
        return Review(source, frozen, soundscape, music, 'required', (), json.dumps(generated, ensure_ascii=False),mode,json.dumps(refs,ensure_ascii=False),duration,context)
    except (KeyError, TypeError, ValueError) as exc:
        raise InputError('invalid original timeline result: ' + str(exc)) from exc


def view_review(profile_root, review):
    if not isinstance(review, Review): raise InputError('invalid review')
    result = assemble_timeline(profile_root, review.source, [s.english for s in review.shots], review.soundscape, review.music, review.mode, json.loads(review.references_json), review.duration, review.context_ko)
    expected = [(s.shot_id, s.start, s.end, s.korean) for s in review.shots]
    actual = [(x['shot_id'], x['start_seconds'], x['end_seconds'], x['visual_action']) for x in result['timeline']]
    if expected != actual: raise ValidationError('timeline changed')
    original = json.loads(review.original_json)
    result['translation_response'] = original['translation_response']
    if 'translation_request' in original: result['translation_request'] = original['translation_request']
    result['semantic_review'] = review.semantic_review
    result['requires_user_approval'] = review.semantic_review != 'approved'
    result['review_shots'] = [{'shot_id':s.shot_id,'start':s.start,'end':s.end,'korean':s.korean,'english':s.english} for s in review.shots]
    result['review_history'] = [{'action':e.action, 'shot_id':e.shot_id, 'before':e.before, 'after':e.after} for e in review.history]
    return result


def revise_shot(profile_root, review, shot_id, english):
    if not isinstance(review, Review) or isinstance(shot_id, bool) or not isinstance(shot_id, int) or not 1 <= shot_id <= len(review.shots):
        raise InputError('invalid shot id')
    english = _check_english(english)
    old = review.shots[shot_id-1]
    if english == old.english: raise InputError('revised description is unchanged')
    new = Shot(old.shot_id, old.start, old.end, old.korean, english)
    updated = Review(review.source, review.shots[:shot_id-1]+(new,)+review.shots[shot_id:], review.soundscape, review.music, 'revised', review.history+(Event('revise',shot_id,old.english,english),), review.original_json, review.mode, review.references_json, review.duration, review.context_ko)
    view_review(profile_root, updated)  # Reject invalid H3 output before committing.
    return updated


def approve_review(profile_root, review):
    view_review(profile_root, review)
    if review.semantic_review == 'approved': raise InputError('already approved')
    return Review(review.source, review.shots, review.soundscape, review.music, 'approved', review.history+(Event('approve'),), review.original_json, review.mode, review.references_json, review.duration, review.context_ko)
