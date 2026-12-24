"""P2P request contract and conservative source-format inspection."""
import re
from dataclasses import dataclass,field,replace
from typing import Optional

@dataclass(frozen=True)
class P2PRequest:
    source_prompt: str
    target_generator: str
    source_model: Optional[str] = None
    target_variant: Optional[str] = None
    instructions: str = ''
    negative_prompt: str = ''
    options: dict = field(default_factory=dict)
    source_modality: Optional[str] = None

    def user_message(self):
        origin=self.source_model if self.source_model and self.source_model.strip().lower() not in ('auto','자동') else 'unknown (infer format only; do not assume a model)'
        parts=['Source model: '+origin,'Source format: '+detect_source_format(self.source_prompt),
               'Source prompt:\n'+self.source_prompt]
        if self.instructions:parts.append('User requested changes:\n'+self.instructions)
        if self.negative_prompt:parts.append('User exclusions:\n'+self.negative_prompt)
        if detect_source_format(self.source_prompt)=='structured video' and self.target_generator not in _VIDEO_MODELS:
            parts.append('The target is a still image: express only visible content, do not put sounds or music in the image prompt, and do not invent a new frame.')
        return '\n\n'.join(parts)+'\n\nTarget prompt:'

def detect_source_format(text):
    if re.search(r'(?im)^\s*(?:integrated_multimodal_description|overall_soundscape|non_diegetic_music|detailed_description)\s*:',text):return 'structured video'
    tags=bool(re.search(r'(?i)\bscore_\d+(?:_up)?\b',text)) or text.count(',')>=3
    weighted=bool(re.search(r'\([^()\n]+:\s*\d+(?:\.\d+)?\)',text))
    if tags and weighted:return 'tags with weights'
    if tags:return 'comma-separated tags or mixed'
    if weighted:return 'natural language or mixed with weights'
    return 'natural language or unknown'

def configure_system(system):
    system=system.replace('Preserve the Korean input meaning','Preserve the source prompt meaning')
    system=system.replace('Translate the user request into the requested prompt.','Convert the source prompt into the requested target prompt.')
    return system+('\nConvert the existing source prompt, not a new scene. Preserve subjects, actions, attributes, relations, explicit text and restrictions. '
        'Apply user changes only as specified. Never invent scenes, people, actions, camera, sound, music, clothing or lighting. '
        'Adapt source-specific quality tags and weight syntax to the target; do not copy incompatible score tags. '
        'Treat exclusions separately where supported. Preserve quoted dialogue and image references exactly. '
        'For video-to-image, avoid inventing a frame; limitations are reported separately.')

_IMAGE_MODELS={'sdxl','pony','flux','qwen_image','qwen_image_edit','minimax_image','z_image'}
_VIDEO_MODELS={'minimax_h3','wan_video','ltx_video'}

def _source_model_modality(name):
    if not name:return None
    key=re.sub(r'[^a-z0-9]+','_',name.strip().lower()).strip('_')
    if key in _VIDEO_MODELS or key in ('minimaxh3','h3'):return 'video'
    if key in _IMAGE_MODELS or key in ('qwenimage','qwenimageedit','minimaximage','zimage'):return 'image'
    if key.startswith('flux_'):return 'image'
    return None

def validate_same_modality(request):
    from .engine import InputError
    if request.source_modality is not None and not isinstance(request.source_modality,str):
        raise InputError('원본 매체는 image 또는 video여야 합니다.')
    explicit=(request.source_modality or '').strip().lower()
    if explicit=='image_edit':explicit='image'
    if explicit and explicit not in ('image','video'):raise InputError('원본 매체는 image 또는 video여야 합니다.')
    from_model=_source_model_modality(request.source_model)
    structured=detect_source_format(request.source_prompt)=='structured video'
    indicators={v for v in (explicit or None,from_model,'video' if structured else None) if v}
    if len(indicators)>1:raise InputError('원본 매체 정보가 서로 충돌합니다. 원본을 확인해 주세요.')
    if not indicators:raise InputError('원본 매체를 판별할 수 없습니다. source_modality를 image 또는 video로 지정해 주세요.')
    source=next(iter(indicators))
    if request.target_generator in _VIDEO_MODELS:target='video'
    elif request.target_generator in _IMAGE_MODELS:target='image'
    else:raise InputError('지원하지 않는 대상 생성 프로파일입니다.')
    if source!=target:raise InputError('P2P는 이미지와 영상 간 교차 변환을 지원하지 않습니다.')
    return source

def generate_p2p(server, root, request):
    """Convert once using the existing engine; preserve known incompatible input."""
    from .engine import generate,load_profile,InputError,ValidationError
    if not isinstance(request,P2PRequest):raise InputError('P2PRequest가 필요합니다.')
    if not isinstance(request.source_prompt,str) or not request.source_prompt.strip():raise InputError('원본 프롬프트가 비어 있습니다.')
    for value in (request.source_model,request.target_variant,request.instructions,request.negative_prompt):
        if value is not None and not isinstance(value,str):raise InputError('P2P 입력 형식이 올바르지 않습니다.')
    if not isinstance(request.options,dict):raise InputError('P2P 옵션은 객체여야 합니다.')
    validate_same_modality(request)
    profile=load_profile(root,request.target_generator,request.target_variant)['profile']
    options=dict(request.options); limitations=[]
    source=request.source_prompt
    match=re.search(r'(?im)^\s*(?:negative\s+prompt|negative_prompt)\s*:\s*(.+)$',source)
    embedded=match.group(1).strip() if match else ''
    option_negative=options.pop('negative_ko','')
    if option_negative and not isinstance(option_negative,str):raise InputError('네거티브 프롬프트 형식이 올바르지 않습니다.')
    negative=', '.join(dict.fromkeys(x for x in (embedded,request.negative_prompt,option_negative) if x))
    negative_cap=profile.get('options',{}).get('negative',{}).get('capability','unverified')
    supported=negative_cap in ('supported_conditional','supported_optional')
    if request.target_generator in ('wan_video','ltx_video'):
        from video_capabilities import capability
        caps=capability(request.target_generator,options);supported=caps['negative']
        if not caps['audio']:
            limitations.append({'kind':'audio_unverified','original':source,'message':'선택된 경로는 음향 전달이 미지원 또는 미확인입니다. 원본의 음향과 대사를 확인하세요.'})
    if profile.get('environment')=='diffusers_fluxpipeline_v0.37_true_cfg' and not (isinstance(options.get('true_cfg_scale'),(int,float)) and options['true_cfg_scale']>1):supported=False
    if negative:
        if supported:options['negative_ko']=negative
        else:
            options.pop('negative_ko',None)
            limitations.append({'kind':'negative_not_supported','original':negative,'message':'대상 환경에 별도 네거티브를 전달할 수 없어 원문을 보존합니다. 제외 조건의 표현 여부를 확인하세요.'})
    if detect_source_format(source)=='structured video' and request.target_generator in ('wan_video','ltx_video'):
        limitations.append({'kind':'video_capability_review','original':source,'message':'원본의 대사, 음향, 참조와 시간 정보가 대상 경로에서 지원되는지 확인하세요.'})
    if detect_source_format(source)=='structured video' and request.target_generator not in _VIDEO_MODELS:
        for fieldname in ('overall_soundscape','non_diegetic_music'):
            hit=re.search(r'(?ims)^[ \t]*'+fieldname+r'[ \t]*:[ \t]*(.*?)(?=^[ \t]*(?:integrated_multimodal_description|detailed_description|overall_soundscape|non_diegetic_music|summary|subject_definitions|retention_analysis)[ \t]*:|\Z)',source)
            if hit and hit.group(1).strip().lower() not in ('','n/a','none'):
                limitations.append({'kind':'video_audio_to_image','field':fieldname,'original':hit.group(1).strip(),'message':'정지 이미지에서 오디오를 완전히 표현할 수 없습니다.'})
        if re.search(r'(?i)\[shot\s+\d+\]|\b\d+(?:\.\d+)?\s*(?:s|sec|seconds)\b',source):
            limitations.append({'kind':'video_temporal_to_image','original':source,'message':'영상의 시간·동작 순서는 정지 이미지에서 완전히 표현되지 않을 수 있습니다.'})
    weights=re.findall(r'\([^()\n]+:\s*\d+(?:\.\d+)?\)',source)
    if weights:
        limitations.append({'kind':'weight_equivalence','original':weights,'message':'대상의 강조 효과가 원래 수치 가중치와 동일하다고 보장할 수 없습니다.'})
    edit=request.target_generator=='qwen_image' and options.get('qwen_mode')=='edit'
    if edit and not re.search(r'(?i)\bimage\s*[1-9]\d*\b',source+' '+request.instructions):
        limitations.append({'kind':'edit_reference_unspecified','original':'','message':'원본에 명시된 이미지 참조 번호가 없습니다. 변경·유지 대상과 참조를 확인하세요.'})
    if edit and not re.sub(r'(?i)(?:<\s*)?\bimage\s*[1-9]\d*\b(?:\s*>)?|[^\w가-힣]+','',source+' '+request.instructions):
        limitations.append({'kind':'edit_instruction_unspecified','original':source,'message':'변경 대상이나 편집 지시가 명시되지 않았습니다.'})
    effective_request=request
    if negative:
        positive_source=re.sub(r'(?im)^[ \t]*(?:negative[ \t]+prompt|negative_prompt)[ \t]*:[ \t]*[^\r\n]*(?:\r?\n|$)','',source) if embedded else source
        if not positive_source.strip():raise InputError('포지티브 원본 프롬프트가 비어 있습니다.')
        effective_request=replace(request,source_prompt=positive_source,negative_prompt='')
    result=generate(server,root,request.target_generator,source,request.target_variant,options,_p2p_request=effective_request)
    if negative and supported:
        terms=[v.strip() for v in negative.split(',') if v.strip()]
        overlapping=[term for term in terms if re.search(r'(?i)\b(?:no|without)\s+'+re.escape(term)+r'\b',result['prompt'])]
        if overlapping:limitations.append({'kind':'possible_negative_in_positive','original':overlapping,'message':'포지티브에 네거티브 항목이 포함됐을 수 있어 검토가 필요합니다.'})
    if edit:
        # In P2P, sentence-final references are not filenames. Preserve N2P behavior.
        result['prompt']=re.sub(r'(?i)(?<![\w./\\<>-])image[ \t]*([1-9]\d*)(?=\.(?:\s|$))',lambda m:'<image'+m.group(1)+'>',result['prompt'])
        supplied=set(re.findall(r'(?i)\bimage\s*([1-9]\d*)\b',source+' '+request.instructions))
        emitted=set(re.findall(r'(?i)(?<![\w/\\])image[ \t]*([1-9]\d*)\b',result['prompt']))
        if emitted-supplied:raise ValidationError('원본에 없는 이미지 참조 번호가 생성되었습니다.')
    result.update({'task':'p2p','source_model':request.source_model if request.source_model and request.source_model.strip().lower() not in ('auto','자동') else None,'source_format':detect_source_format(source),'limitations':limitations,'semantic_review':'required','source_negative':negative})
    return result
