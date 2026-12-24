"""Validated, model-independent input preparation for the Beta 2 video UI."""
from pathlib import Path
import math
from babel_phase2.timeline import parse
from babel_phase2.engine import InputError

_FIELDS={
 'T2VA':('start','end','retention','instructions'),
 'I2VA':('start','end','retention','instructions'),
 'FL2VA':('start','end','retention','instructions'),
 'L2VA':('start','end','retention','instructions'),
 'reference':('start','end','retention','instructions'),
}
_AUDIO=('dialogue','ambience','effects','music','instructions')

def prepare_video(mode, duration, values, image_path=None, timeline_text='', audio_enabled=False, audio=None):
    if mode not in _FIELDS:raise InputError('지원하지 않는 영상 모드입니다.')
    if isinstance(duration,bool) or not isinstance(duration,(int,float)) or not math.isfinite(duration) or duration<=0:raise InputError('영상 길이는 양수여야 합니다.', 'duration')
    if not isinstance(values,dict) or set(values)-set(_FIELDS[mode]):raise InputError('지원하지 않는 영상 입력 항목입니다.')
    if any(not isinstance(v,str) for v in values.values()):raise InputError('영상 입력은 문자열이어야 합니다.')
    # Text prompt authoring does not consume image files.
    if not isinstance(timeline_text,str):raise InputError('타임라인은 문자열이어야 합니다.', 'timeline')
    shots=[]
    if timeline_text:
        try:shots=parse(timeline_text)
        except (ValueError,TypeError) as exc:raise InputError(str(exc), 'timeline') from exc
        if any(shot['end']>duration for shot in shots):raise InputError('타임라인이 영상 길이를 초과합니다.', 'timeline_duration')
    if not isinstance(audio_enabled,bool):raise InputError('오디오 상태가 잘못되었습니다.')
    audio={} if audio is None else audio
    if not isinstance(audio,dict) or set(audio)-set(_AUDIO) or any(not isinstance(v,str) for v in audio.values()):raise InputError('오디오 입력이 잘못되었습니다.')
    return {'mode':mode,'duration_seconds':duration,'visual':dict(values),'timeline':shots,'audio_enabled':audio_enabled,'audio':dict(audio) if audio_enabled else {}}
