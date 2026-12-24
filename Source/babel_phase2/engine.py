"""Load exactly one Phase 1 profile and produce a validated prompt result."""
import json
from pathlib import Path
import re
import time
from session_log import log
from response_cleanup import strip_response_preamble
from .request_policy import N2PRequest, assemble_base_system, positive_system
from .output_policy import append_missing_triggers, append_video_triggers

class InputError(ValueError):
    def __init__(self,message,field_code=None):
        self.field_code=field_code
        super().__init__(message)
class ProfileError(ValueError): pass
class ValidationError(ValueError):
    def __init__(self, message, code='E3001'):
        self.code=code
        super().__init__(f'{code}: {message}')

PREFIX='score_9, score_8_up, score_7_up, score_6_up, score_5_up, score_4_up'
GEMMA_H3_MESSAGE='현재 선택한 Gemma 모델은 MiniMax H3 프로파일을 지원하지 않습니다. 해당 프로파일을 사용하려면 지원되는 Qwen 모델을 선택해 주세요.'

def ensure_compatible(server,generator):
    # Official support is advisory; runtime compatibility is determined by the server.
    return None

def normalize_edit_references(text):
    pattern=r'(?i)(?<![\w./\\<>-])(?:<[ \t]*image[ \t]*([1-9]\d*)[ \t]*>(?![<>])|image[ \t]*([1-9]\d*)(?![\w./\\<>-])(?![ \t]*\.[A-Za-z0-9]{1,8}\b))'
    return re.sub(pattern,lambda m:'<image'+(m.group(1) or m.group(2))+'>',text)

def load_profile(root, generator, variant=None):
    if not re.fullmatch(r'[a-z0-9_]+',generator or '') or (variant is not None and not re.fullmatch(r'[a-z0-9_]+',variant)):
        raise ProfileError('invalid model/profile id')
    directory=Path(root)/generator
    if variant: directory=directory/'variants'/variant
    try:
        p=json.loads((directory/'profile.json').read_text(encoding='utf-8-sig'))
        rules=json.loads((directory/'rules.json').read_text(encoding='utf-8-sig'))
        output=json.loads((directory/'output.json').read_text(encoding='utf-8-sig'))
        system=(directory/'system.txt').read_text(encoding='utf-8-sig')
        examples=json.loads((directory/'examples.json').read_text(encoding='utf-8-sig'))
    except (OSError,json.JSONDecodeError) as e: raise ProfileError('profile file missing or invalid: '+str(e)) from e
    if p.get('generator_id')!=generator or any(x.get('generator_id')!=generator or x.get('profile_id')!=p.get('profile_id') for x in (rules,output,examples)):
        raise ProfileError('profile identity mismatch')
    if variant and p.get('profile_id')!=variant: raise ProfileError('variant identity mismatch')
    return {'profile':p,'rules':rules,'output':output,'system':system}

def _timeline(shots,duration):
    if not isinstance(shots,list) or not shots: raise InputError('timeline requires editable shot records')
    last=0
    for index,shot in enumerate(shots,1):
        if not isinstance(shot,dict) or shot.get('shot_id')!=index: raise InputError('timeline shot IDs must be sequential')
        a,b=shot.get('start_seconds'),shot.get('end_seconds')
        if isinstance(a,bool) or isinstance(b,bool) or not isinstance(a,(int,float)) or not isinstance(b,(int,float)) or a<last or b<=a or (duration is not None and b>duration):
            raise InputError('invalid timeline range')
        last=b
    return shots

def _fields(text, names, preserve_audio=False):
    """Recognize only named headers; never fabricate a missing field's value."""
    positions=[]
    for name in names:
        # Exact words, with underscore/space/hyphen separators only. A bare
        # heading needs a delimiter, or must occupy a whole line by itself.
        label=r'[_\s-]+'.join(re.escape(part) for part in name.split('_'))
        pattern=(r'(?im)(?<!\S)(?:(?P<wrapped>\[\s*'+label+r'\s*[:=])'
                 r'|\[\s*'+label+r'\s*\]\s*[:=]?'
                 r'|'+label+r'\s*[:=]|'+label+r'\s*(?=\r?$))')
        hits=list(re.finditer(pattern,text))
        if not hits: raise ValidationError('missing field: '+name, 'E3002')
        if len(hits)!=1: raise ValidationError('duplicate field: '+name)
        positions.append((hits[0].start(),hits[0].end(),name,bool(hits[0].group('wrapped'))))
    positions.sort(key=lambda x:x[0])
    if text[:positions[0][0]].strip(): raise ValidationError('unexpected content before first field')
    fields={}
    for i,(_,end,name,wrapped) in enumerate(positions):
        value=text[end:(positions[i+1][0] if i+1<len(positions) else len(text))].strip()
        if wrapped:
            depth=1
            for index,char in enumerate(value):
                if char=='[': depth+=1
                elif char==']':
                    depth-=1
                    if depth==0 and index!=len(value)-1: raise ValidationError('content after bracket field: '+name)
                    if depth<0: raise ValidationError('unbalanced bracket field: '+name)
            if depth!=0: raise ValidationError('unclosed bracket field: '+name)
            value=value[:-1].strip()
        if len(value)>=2 and value[0]==value[-1]=='"': value=value[1:-1].strip()
        if not (preserve_audio and name in ('overall_soundscape','non_diegetic_music')):
            value=strip_response_preamble(value, shot=True)
        if not value.strip(): raise ValidationError('empty field: '+name, 'E3002')
        fields[name]=value
    return {name:fields[name] for name in names}

def _audible_conflict(visual, pattern):
    """Flag only clear positive wording; never infer missing sound or music."""
    for match in re.finditer(pattern,visual,re.I):
        prefix=visual[max(0,match.start()-24):match.start()]
        if not re.search(r'\b(?:no|not|without|neither|nor)\b[^.!?]*$',prefix,re.I):
            return True
    return False

def _complete_chat(server, system, user, request=None, negative=None):
    if request is not None and hasattr(type(server), 'chat_p2p'):
        result = server.chat_p2p(system, user, request, negative)
    else:
        result = server.chat(system, user)
    if result.get('finish_reason') == 'length':
        raise ValidationError('TRUNCATED_OUTPUT: 출력 토큰 한도에 도달했습니다.', 'E1005')
    return result


def generate(server,root,generator,source,variant=None,options=None,*,_p2p_request=None):
    ensure_compatible(server,generator)
    if _p2p_request is not None:
        from .p2p import P2PRequest,validate_same_modality
        if not isinstance(_p2p_request,P2PRequest) or _p2p_request.target_generator!=generator or _p2p_request.target_variant!=variant:
            raise InputError('P2P 요청과 대상 프로파일이 일치하지 않습니다.')
        validate_same_modality(_p2p_request)
    if not isinstance(source,str) or not source.strip(): raise InputError('Korean input is empty')
    log('INFO','PROFILE',f'generator={generator} variant={variant or "default"} mode={(options or {}).get("mode", "normal")}')
    options=options or {}; loaded=load_profile(root,generator,variant); p=loaded['profile']; system=loaded['system']; out=loaded['output']
    negative=options.get('negative_ko')
    if negative and not isinstance(negative,str): raise InputError('negative must be text')
    capability=p.get('options',{}).get('negative',{}).get('capability','unverified')
    if generator in ('wan_video','ltx_video'):
        from video_capabilities import capability as video_capability
        video_caps=video_capability(generator,options)
        if video_caps['negative']:capability='supported_conditional'
    if negative and capability not in ('supported_conditional','supported_optional'): raise InputError('negative prompt unavailable or unverified for selected environment')
    if negative and p.get('environment')=='diffusers_fluxpipeline_v0.37_true_cfg' and not (isinstance(options.get('true_cfg_scale'),(int,float)) and options['true_cfg_scale']>1): raise InputError('Flux true CFG requires true_cfg_scale > 1')
    tag_enabled=options.get('tags_enabled',False)
    tags=options.get('tags',[])
    if not isinstance(tags,list) or any(not isinstance(x,str) or not x for x in tags): raise InputError('tags must be nonempty strings')
    if not tag_enabled and tags: raise InputError('tags supplied while disabled')
    mode=options.get('mode','T2VA'); timeline=options.get('timeline_enabled',False); refs=options.get('references',[]); duration=options.get('duration_seconds')
    request=_p2p_request if _p2p_request is not None else N2PRequest(source,generator,variant)
    system=assemble_base_system(loaded,generator,mode,getattr(server,'adapter',None))
    if _p2p_request is not None:
        from .p2p import configure_system
        system=configure_system(system)
    if generator=='qwen_image':
        qwen_mode=options.get('qwen_mode','generation')
        if qwen_mode not in ('generation','edit'): raise InputError('invalid Qwen-Image mode')
        if qwen_mode=='generation':
            system+='\nWrite a natural English scene description based on the user request. Preserve explicitly requested image text exactly. Add no unrequested people, text, style, or quality modifiers.'
        else:
            system+='\nWrite direct editing instructions describing only the requested changes and relevant requested preservation. Preserve quoted text exactly. Do not claim to have seen the source image or invent its contents.'
    elif options.get('qwen_mode') is not None:
        raise InputError('Qwen-Image mode belongs only to Qwen-Image')
    if generator=='pony':
        # Host applies score/source/rating tokens exactly; do not prime the small LLM
        # with the model's name as a scene subject. Original file stays unchanged.
        system=system.replace('Write a Pony Diffusion V6 XL image prompt. Begin with the specified score prefix. Add a source or rating tag only if selected. Describe the user scene in natural language and optional relevant tags.','Describe only the scene requested by the user. Do not add headers, scores, sources, or tags.')
        allowed=p['options']['pony_tags']; selected=[]
        for key,field in [('source_tag','allowed_source'),('rating_tag','allowed_rating')]:
            val=options.get(key)
            if val and val not in allowed[field]: raise InputError('invalid Pony '+key)
            if val: selected.append(val)
    if generator=='minimax_h3':
        if mode not in ('T2VA','I2VA','FL2VA','L2VA','reference'): raise InputError('invalid H3 mode')
        if not isinstance(refs,list): raise InputError('references must be a list')
        if any(not isinstance(x,dict) or not isinstance(x.get('label'),str) or not re.fullmatch(r'<(?:Picture|Video|Audio) [1-9]\d*>',x['label']) or not isinstance(x.get('role'),str) or not x['role'].strip() for x in refs): raise InputError('references require valid labels and roles')
        if len({x['label'] for x in refs})!=len(refs): raise InputError('duplicate reference label')
        required={'T2VA':0,'I2VA':1,'FL2VA':2,'L2VA':1}
        # Prompt authoring does not require physical generation assets. Validate
        # explicit reference metadata when supplied; empty means unspecified.
        if refs and mode in required and len(refs)!=required[mode]: raise InputError('wrong number of reference images')
        if refs and mode in ('I2VA','FL2VA','L2VA') and [x['label'] for x in refs]!=['<Picture '+str(i)+'>' for i in range(1,required[mode]+1)]: raise InputError('reference images must follow Picture order')
        expected_roles={'I2VA':['first frame'],'FL2VA':['first frame','last frame'],'L2VA':['last frame']}
        if refs and mode in expected_roles and [x['role'] for x in refs]!=expected_roles[mode]: raise InputError('reference roles must match selected mode')
        if duration is not None and (isinstance(duration,bool) or not isinstance(duration,(int,float)) or duration<=0): raise InputError('duration must be positive seconds')
        if mode in ('FL2VA','L2VA') and (isinstance(duration,bool) or not isinstance(duration,(float,int)) or duration<=0): raise InputError('final frame requires positive duration')
        if timeline: _timeline(options.get('shots'),duration)
        elif options.get('shots'): raise InputError('shots require timeline_enabled')
        fields=out['reference_mode_contract']['field_order'] if mode=='reference' else out['base_mode_contract']['field_order']
        system+='\nUse exactly these field labels in order, each on its own line followed by a colon: '+', '.join(fields)+'. Include [Shot 1] in the visual description. Do not add any other fields. If no sound or music is requested, use N/A. Never invent sound, people, locations, cameras or details. Mode: '+mode+'.'
        if not timeline: system+=' Do not create extra shots or shot time ranges.'
        else: system+=' Use only these user-editable shot records: '+json.dumps(options['shots'],ensure_ascii=False)+'.'
        if refs: system+=' Reference assets and roles: '+json.dumps(refs,ensure_ascii=False)+'.'
        if duration is not None: system+=' Duration seconds: '+str(duration)+'.'
    else:
        if timeline or options.get('shots') or options.get('mode'): raise InputError('video mode belongs only to H3')
    if generator in ('wan_video','ltx_video'):
        video_mode=options.get('video_mode','T2V')
        if video_mode not in ('T2V','I2V','FL2V'):raise InputError('invalid video mode')
        system+='\nSelected mode: '+video_mode+'. Apply only the instruction for this selected mode.'
        if video_caps['audio']:system+=' Explicitly describe requested audible sound as sound. Rain sound is heard only if the user requests it. Preserve dialogue verbatim. Do not invent any audio.'
        else:system+=' The target audio path is unavailable or unverified. Describe only visible action; do not invent audio.'
    main_system=positive_system(system,generator)
    if (_p2p_request is not None and generator=='flux'
            and getattr(getattr(server,'adapter',None),'family',None)=='qwen35'
            and getattr(server.adapter,'size_label',None)=='4B'):
        from .p2p_budget import numbered_flux_system
        main_system=numbered_flux_system(main_system,_p2p_request)
    user_message=request.user_message()
    quoted=[]
    if generator in ('wan_video','ltx_video'):
        quoted=re.findall(r'"[^"\n]+"|“[^”\n]+”',user_message)
        if quoted:main_system+='\nKeep each quoted utterance exactly as supplied, including its punctuation and spelling.'
    result=_complete_chat(server,main_system,user_message,_p2p_request)
    raw=result['text']
    if quoted:
        matches=list(re.finditer(r'"[^"\n]+"|“[^”\n]+”',raw))
        if len(matches)!=len(quoted):raise ValidationError('인용문 보존에 실패했습니다. 원문을 확인하고 다시 시도하세요.', 'E3001')
        repaired=[];cursor=0
        for match,original in zip(matches,quoted):
            given=match.group(0)[1:-1];expected=original[1:-1]
            if given.rstrip('.,!?')!=expected.rstrip('.,!?'):
                raise ValidationError('인용문 보존에 실패했습니다. 원문을 확인하고 다시 시도하세요.', 'E3001')
            repaired.extend((raw[cursor:match.start()],original));cursor=match.end()
        repaired.append(raw[cursor:]);raw=''.join(repaired)
    attempts=1
    if generator=='minimax_h3' and mode=='reference':
        try:
            check=_fields(raw,fields)
            bad=any(check[k].strip().casefold() in ('n/a','none','not applicable','없음') or re.search(r'[가-힣]',check[k]) for k in ('subject_definitions','summary','retention_analysis','detailed_description'))
        except ValidationError:bad=True
        if bad:
            result=_complete_chat(server,system+'\nTranslate Korean descriptions into English. subject_definitions, summary, retention_analysis and detailed_description must all contain relevant English descriptions, not N/A. Do not add any new people, scenery or actions. Preserve dialogue exactly.',request.user_message(),_p2p_request)
            raw=result['text'];attempts=2;log('WARNING','INFERENCE','Retry: reference output validation')
    if generator=='pony' and (raw in system or re.match(r'(?im)^\s*(score|description|source|tags)\s*:',raw)):
        # A single fresh request is used when the model echoes instructions or
        # emits metadata; score and selected tags remain host-controlled.
        if _p2p_request is None:
            result=_complete_chat(server,'Translate the Korean scene into English. Preserve every subject, object and action. Output only the scene, without a heading.','한국어: '+source+'\n영어:')
        else:
            result=_complete_chat(server,system+'\nDo not output metadata headings or score tags.',request.user_message(),_p2p_request)
        raw=result['text']; attempts=2;log('WARNING','INFERENCE','Retry: Pony instruction echo')
    if not raw: raise ValidationError('EMPTY_OUTPUT', 'E1001')
    if _p2p_request is not None and generator!='pony' and re.search(r'(?i)\bscore_[0-9]+(?:_up)?\b',raw): raise ValidationError('incompatible PONY score tags in target output')
    if '```' in raw: raise ValidationError('FENCED_OUTPUT', 'E1002')
    if '<think>' in raw: raise ValidationError('REASONING_OUTPUT', 'E1004')
    if raw in system or re.match(r'(?i)^write (an? |a detailed |a concise |a natural-language )',raw): raise ValidationError('ECHOED_OUTPUT: model repeated prompt-writing instructions', 'E1003')
    if generator=='pony' and re.search(r'(?im)^\s*(score|description|source|tags)\s*:',raw): raise ValidationError('model added metadata headings')
    log('DEBUG','VALIDATOR','Structural output validation passed')
    prompt=strip_response_preamble(raw) if generator!='minimax_h3' else raw
    if _p2p_request is not None and result.get('p2p_budget'):
        from .p2p_budget import restore_long_flux
        prompt=restore_long_flux(prompt,main_system,_p2p_request,result['p2p_budget'])
    if generator=='qwen_image' and options.get('qwen_mode','generation')=='edit':prompt=normalize_edit_references(prompt)
    if not prompt.strip(): raise ValidationError('EMPTY_OUTPUT', 'E1001')
    fields_data=None
    if generator=='pony':
        from .pony_scores import assemble
        original = _p2p_request.source_prompt if _p2p_request is not None else source
        prompt = assemble(prompt, original, selected, PREFIX)
    if generator=='minimax_h3':
        fields_data=_fields(prompt,fields, preserve_audio=getattr(server,'preserve_audio_input',False))
        if any(not x for x in fields_data.values()): raise ValidationError('empty H3 field')
        visual='detailed_description' if mode=='reference' else 'integrated_multimodal_description'
        required_content=[visual]
        if mode=='reference': required_content+=['subject_definitions','summary','retention_analysis']
        if any(fields_data[name].strip().casefold() in ('n/a','none','not applicable','없음') for name in required_content):
            raise ValidationError('required H3 content is absent')
        if mode=='reference' and any(re.search(r'[가-힣]',fields_data[k]) for k in ('subject_definitions','summary','retention_analysis')):
            raise ValidationError('reference descriptions were not translated to English')
        absent=lambda value:value.strip().casefold() in ('n/a','none','not applicable','없음')
        if absent(fields_data['overall_soundscape']) and _audible_conflict(fields_data[visual],r'\b(?:sound|sounds)\s+(?:is|are)\s+(?:heard|audible)\b'):
            raise ValidationError('audible sound is missing from soundscape')
        if absent(fields_data['non_diegetic_music']) and _audible_conflict(fields_data[visual],r'\b(?:background\s+music|music\s+plays|piano\s+melody\s+plays)\b'):
            raise ValidationError('audible music is missing from music field')
        if not re.search(r'\[Shot\s+1\]',fields_data[visual],re.I): raise ValidationError('visual field missing first shot')
        if not timeline and re.search(r'\[Shot\s+[2-9]\d*\]',prompt,re.I): raise ValidationError('extra shot with timeline disabled')
        if timeline and any(not re.search(r'\[Shot\s+'+str(s['shot_id'])+r'\]',prompt,re.I) for s in options['shots']): raise ValidationError('missing timeline shot')
        prompt='\n\n'.join(name+': '+fields_data[name] for name in fields)
        if refs and mode=='I2VA': anchor='For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.'
        elif refs and mode=='FL2VA': anchor=f'How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the {duration:.2f}-second mark of the target video.'
        elif refs and mode=='L2VA': anchor=f'How the reference pictures align with the target video — <Picture 1> (from [Shot 1]) aligns with the {duration:.2f}-second mark of the target video.'
        else: anchor=''
        if anchor:
            # Host owns alignment, not Qwen; remove any preamble before the first documented field.
            prompt=anchor+'\n\n'+prompt
    if tag_enabled:prompt=(append_video_triggers if generator in ('wan_video','ltx_video') else append_missing_triggers)(prompt,tags)
    response={'generator_id':generator,'profile_id':p['profile_id'],'model_version':p['model_version'],'prompt':prompt,'raw_qwen_output':raw,'attempts':attempts,'fields':fields_data,'user_tags':tags if tag_enabled else [],'lora_loader':options.get('lora_loader',[]),'timing':{k:result.get(k) for k in ('first_token_seconds','total_seconds','finish_reason','memory')},'validation':'structural_only','semantic_review':'required'}
    if generator in ('wan_video','ltx_video') and not video_caps['audio'] and _p2p_request is None:
        response['limitations']=[{'kind':'audio_unverified','original':source,'message':'이 경로에서는 음향·대사 전달이 미지원 또는 미확인입니다. 원문을 보존했으므로 해당 내용을 확인하세요.'}]
    if timeline: response['timeline']=options['shots']
    if negative:
        neg=_complete_chat(server,('Translate only the supplied exclusions into concise English phrases. Preserve protected text exactly. Keep the scope of each exclusion. Return only exclusions separated by commas. Add no defaults or headings.' if generator in ('wan_video','ltx_video') else system+'\nThis request is NEGATIVE ONLY: output only English exclusions; do not add score prefixes or scene descriptions.'),'Translate only these exclusions into English: '+negative,_p2p_request,negative)
        n=strip_response_preamble(neg['text']).strip()
        if not n or '```' in n: raise ValidationError('invalid negative output')
        response['negative']=n; response['negative_timing']={k:neg.get(k) for k in ('first_token_seconds','total_seconds','memory')}
    return response
