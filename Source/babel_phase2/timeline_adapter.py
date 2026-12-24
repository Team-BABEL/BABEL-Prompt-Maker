"""Opt-in experimental H3 timeline assembly; no model call or semantic approval."""
from . import timeline
from .engine import generate, InputError

class _PreparedResponse:
    preserve_audio_input = True
    def __init__(self, text): self.text = text
    def chat(self, system, user, **kwargs):
        return {'text': self.text, 'finish_reason': 'stop'}

def assemble_timeline(profile_root, korean_shots, english_descriptions, soundscape, music, mode="T2VA", references=None, duration=None, context_ko=""):
    """Assemble supplied translations; caller must separately review semantics."""
    if not all(isinstance(value, str) for value in (korean_shots, soundscape, music)):
        raise InputError('timeline source and audio fields must be text')
    try:
        shots = timeline.parse(korean_shots)
        raw = timeline.assemble(shots, english_descriptions, soundscape, music)
        timeline.validate(shots, raw)
    except (TypeError, ValueError) as exc:
        raise InputError('invalid experimental timeline: ' + str(exc)) from exc
    records = [{'shot_id': i, 'start_seconds': shot['start'], 'end_seconds': shot['end'],
                'visual_action': shot['description_ko']} for i, shot in enumerate(shots, 1)]
    if mode not in ('T2VA','I2VA','FL2VA','L2VA'): raise InputError('지원하지 않는 타임라인 모드입니다.')
    if not isinstance(context_ko,str): raise InputError('타임라인 배경은 문자열이어야 합니다.')
    references=[] if references is None else references
    options = {'mode': mode, 'references': references, 'timeline_enabled': True, 'duration_seconds': shots[-1]['end'] if duration is None else duration, 'shots': records}
    result = generate(_PreparedResponse(raw), profile_root, 'minimax_h3', korean_shots, options=options)
    if mode!='T2VA' or references or duration is not None or context_ko:
        result.update(timeline_mode=mode,timeline_references=references,timeline_duration=duration,timeline_context=context_ko)
    result['semantic_review'] = 'required'
    result['experimental'] = True
    return result

