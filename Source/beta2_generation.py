"""Beta 2 helpers: independent audio and explicit-exclusion negative prompts."""
import json,re,unicodedata
from session_log import log
from response_cleanup import strip_response_preamble
from babel_phase2.engine import InputError,ValidationError,load_profile

NEGATIVE_SUPPORT={'supported_conditional','supported_optional'}

def negative_available(profile_root,generator,variant,options=None):
    profile=load_profile(profile_root,generator,variant)['profile']
    if generator in ('wan_video','ltx_video'):
        from video_capabilities import capability
        return capability(generator,options)['negative']
    if profile.get('options',{}).get('negative',{}).get('capability','unverified') not in NEGATIVE_SUPPORT:return False
    if profile.get('environment')=='diffusers_fluxpipeline_v0.37_true_cfg':
        scale=(options or {}).get('true_cfg_scale')
        if isinstance(scale,bool) or not isinstance(scale,(int,float)) or scale<=1:return False
    return True

def generate_negative(server,profile_root,generator,variant,source,positive,options=None):
    if not negative_available(profile_root,generator,variant,options):raise InputError('이 프로파일 또는 실행 설정에서는 네거티브 지원이 확인되지 않았습니다.')
    if not isinstance(source,str) or not source.strip() or not isinstance(positive,str) or not positive.strip():raise InputError('원문과 프롬프트가 필요합니다.')
    profile=load_profile(profile_root,generator,variant)
    system=('Translate only the explicit exclusions. Preserve their scope and protected strings. ' if generator in ('wan_video','ltx_video') else profile['system'])+'\nReturn only a JSON object with key negative. List only exclusions explicitly requested by the user, in English. If none, return an empty string. Never add generic defects or negate the intended subject.'
    user='한국어 원문: '+source+'\nPositive prompt: '+positive+'\nJSON:'
    intended=re.sub(r'\b(?:no|without)\s+[^,.;]+','',positive,flags=re.I)
    responses=[]
    for attempt in range(2):
        r=server.chat(system,user);responses.append(r)
        if not isinstance(r,dict) or r.get('finish_reason')!='stop':raise ValidationError('네거티브 응답이 불완전합니다.')
        try:obj=json.loads(r.get('text',''))
        except (ValueError,TypeError) as exc:raise ValidationError('네거티브 JSON 응답이 유효하지 않습니다.') from exc
        if not isinstance(obj,dict) or set(obj)!={'negative'} or not isinstance(obj['negative'],str):raise ValidationError('네거티브 필드가 유효하지 않습니다.')
        text=strip_response_preamble(obj['negative']).strip()
        if obj['negative'].strip() and not text:raise ValidationError('네거티브 필드가 유효하지 않습니다.')
        if re.search(r'[가-힣]|<think>|```',text):raise ValidationError('영어 네거티브 형식이 아닙니다.')
        items=[]
        for item in text.split(','):
            item=re.sub(r'^(?:no|without|avoid)\s+','',item.strip(),flags=re.I).strip()
            if item and item.casefold() not in [x.casefold() for x in items]:items.append(item)
        conflicts=[term for term in items if re.search(r'(?<!\w)'+re.escape(term)+r'(?!\w)',intended,re.I)]
        if not conflicts:return {'negative':', '.join(items),'semantic_review':'required','raw':r,'responses':responses}
        remaining=[item for item in items if item not in conflicts]
        if remaining:return {'negative':', '.join(remaining),'semantic_review':'required','raw':r,'responses':responses,'discarded_conflicts':conflicts}
        user+='\nThe previous answer incorrectly excluded positive elements: '+', '.join(conflicts)+'. Keep these elements; return only the explicitly excluded items as JSON.'
    raise ValidationError('네거티브가 프롬프트와 충돌합니다. 원문과 결과를 검토해 주세요.')

def generate_audio(server,profile_root,audio):
    """Call the scoped audio pipeline using the current generation request."""
    from audio_pipeline import generate
    from session_log import log,request_id
    def record(event):
        level='ERROR' if event.get('stage')=='audio_error' else 'DEBUG'
        log(level,'AUDIO',json.dumps(event,ensure_ascii=False))
    result=generate(server,audio,request_id=request_id(),log_event=record)
    responses=result.get('responses',[])
    result['raw']=responses[-1] if responses else None
    return result
