"""RC05 phase 2 scoped-constraint prototype; not product code."""
import json,re,unicodedata
from response_cleanup import strip_response_preamble
def contains_hangul(text):
 for c in unicodedata.normalize('NFC',text):
  n=ord(c)
  if 0xAC00<=n<=0xD7A3 or 0x1100<=n<=0x11FF or 0x3130<=n<=0x318F or 0xA960<=n<=0xA97F or 0xD7B0<=n<=0xD7FF:return True
 return False
SYSTEM=('Translate each JSON value into concise English. Return a flat JSON object with exactly the same keys. '
        'Preserve every specific sound and action, including whispers, and every detail and negation. Distinguish volume from physical size and from musical mood or grandeur. '
        'Translate instructions as instructions; do not add sounds, explanations or Markdown.')
FIELD_KEYS=('voice','ambience','effects','music')
SCOPES=('all_audio','soundscape','dialogue','voice','ambience','effects','music')
class AudioError(ValueError):
 def __init__(self,code,reason,first=None):self.code=code;self.reason=reason;self.first=first;super().__init__(f'{code}: {reason}')
def _nonempty(x):return isinstance(x,str) and bool(x.strip())
def _english(x):return _nonempty(x) and x.strip().casefold() not in ('n/a','none','null','not applicable') and not contains_hangul(x)

def _input(data):
 if not isinstance(data,dict) or set(data)-{'enabled','fields','speakers','dialogues','instructions'}:raise AudioError('A3101','invalid input object')
 fields=data.get('fields',{});speakers=data.get('speakers',[]);dialogs=data.get('dialogues',[]);instructions=data.get('instructions',[])
 if not isinstance(fields,dict) or set(fields)-set(FIELD_KEYS) or not all(isinstance(x,list) for x in (speakers,dialogs,instructions)):raise AudioError('A3101','input schema')
 active={};inactive={}
 for key,field in fields.items():
  if not isinstance(field,dict) or set(field)!={'enabled','text'} or type(field['enabled']) is not bool or not isinstance(field['text'],str):raise AudioError('A3101','field schema')
  if field['enabled']:
   if not _nonempty(field['text']):raise AudioError('A3101','active field empty: '+key)
   active[key]=field['text']
  else:inactive[key]=field['text']
 ids={}
 for s in speakers:
  if not isinstance(s,dict) or set(s) not in ({'id','name','voice_description'},{'id','name','voice_description','voice_enabled'}) or not all(isinstance(s[k],str) for k in ('id','name','voice_description')) or ('voice_enabled' in s and type(s['voice_enabled']) is not bool) or not re.fullmatch(r'S[0-9]{2,3}',s['id']) or s['id'] in ids:raise AudioError('A3105','invalid or duplicate speaker')
  if s.get('voice_enabled') is True and not _nonempty(s['voice_description']):raise AudioError('A3101','active speaker voice empty')
  ids[s['id']]=s
 for d in dialogs:
  if not isinstance(d,dict) or set(d)!={'speaker_id','text','enabled'} or type(d['enabled']) is not bool or not isinstance(d['text'],str) or not isinstance(d['speaker_id'],str):raise AudioError('A3101','dialogue schema')
  if d['enabled'] and d['speaker_id'] and d['speaker_id'] not in ids:raise AudioError('A3105','unknown speaker')
  if d['enabled'] and not _nonempty(d['text']):raise AudioError('A3101','active dialogue empty')
 inactive_dialogues=[d for d in dialogs if not d['enabled']]
 live=[d for d in dialogs if d['enabled']]
 instruction_indices=[i for i,ins in enumerate(instructions,1) if not (isinstance(ins,dict) and ins.get('enabled') is False)]
 inactive_instructions=[ins for ins in instructions if isinstance(ins,dict) and ins.get('enabled') is False]
 instructions=[ins for ins in instructions if not (isinstance(ins,dict) and ins.get('enabled') is False)]
 used={d['speaker_id'] for d in live if d['speaker_id']}
 has_sound=bool(live or any(k in active for k in ('voice','ambience','effects')))
 if instructions and not (has_sound or 'music' in active):raise AudioError('A3106','instruction without audio')
 for ins in instructions:
  if not isinstance(ins,dict) or set(ins) not in ({'text','targets'},{'text','targets','enabled'}) or ('enabled' in ins and type(ins['enabled']) is not bool) or not _nonempty(ins['text']) or not isinstance(ins['targets'],list) or not ins['targets'] or any(not isinstance(t,str) for t in ins['targets']) or len(ins['targets'])!=len(set(ins['targets'])):raise AudioError('A3106','instruction schema')
  if re.search(r'(?:음악|배경음악|환경음|효과음|발소리|빗소리|대사|목소리)\s*(?:은|는|이|가|을|를)?\s*(?:없|제외|금지|들리지\s*않|들리지\s*않게)',ins['text'],re.I):raise AudioError('A3106','negative presence instruction conflicts with an active target; clarify')
  mentioned=set()
  for label,pattern in {'music':r'배경음악|음악|\bmusic\b', 'ambience':r'환경음|빗소리|\b(?:ambience|rain)\b', 'effects':r'효과음|발소리|\b(?:effects?|footsteps?)\b', 'voice':r'목소리|음성|\bvoice\b', 'dialogue':r'대사|\bdialogue\b'}.items():
   if re.search(pattern,ins['text'],re.I):mentioned.add(label)
  selected=set(ins['targets'])
  allowed=set(selected)
  if 'soundscape' in selected:allowed.update(('dialogue','voice','ambience','effects'))
  if any(t.startswith('speaker:') for t in selected):allowed.update(('dialogue','voice'))
  if 'all_audio' in selected:
   if re.search(r'제외|빼고|except|excluding|without',ins['text'],re.I):raise AudioError('A3107','excluded target requires explicit scopes')
   if mentioned and not re.search(r'모든|전체|전부|\ball\b|\bevery\b',ins['text'],re.I):raise AudioError('A3107','specific target conflicts with all-audio scope')
   allowed.update(FIELD_KEYS+('dialogue',))
  if mentioned and not mentioned.issubset(allowed):raise AudioError('A3107','explicit target text conflicts with selected scope')
  if 'all_audio' in ins['targets'] and len(ins['targets'])>1:raise AudioError('A3107','redundant all-audio targets')
  if 'soundscape' in ins['targets'] and any(x in ins['targets'] for x in ('dialogue','voice','ambience','effects')):raise AudioError('A3107','overlapping soundscape targets')
  # Explicit exclusive words override a contradictory selected scope.
  exclusive=[]
  for label,pattern in {'music':r'(?:배경음악|음악)\s*만|\bonly\s+(?:the\s+)?music\b',
                        'ambience':r'환경음\s*만|\bonly\s+(?:the\s+)?ambience\b',
                        'effects':r'효과음\s*만|\bonly\s+(?:the\s+)?effects\b',
                        'voice':r'(?:음성|목소리)\s*만|\bonly\s+(?:the\s+)?voice\b',
                        'dialogue':r'대사\s*만|\bonly\s+(?:the\s+)?dialogue\b'}.items():
   if re.search(pattern,ins['text'],re.I):exclusive.append(label)
  if len(exclusive)==1 and set(ins['targets'])!={exclusive[0]}:raise AudioError('A3107','explicit exclusive scope conflicts with selected target')
  for target in ins['targets']:
   if not isinstance(target,str) or (target not in SCOPES and not target.startswith('speaker:')):raise AudioError('A3107','ambiguous or invalid scope')
   if target=='soundscape' and not has_sound:raise AudioError('A3107','inactive soundscape')
   if target=='dialogue' and not live:raise AudioError('A3107','inactive dialogue')
   if target in FIELD_KEYS and target not in active:raise AudioError('A3107','inactive target: '+target)
   if target.startswith('speaker:') and target[8:] not in used:raise AudioError('A3107','inactive speaker')
 expanded=[]
 for source_index,ins in zip(instruction_indices,instructions):
  targets=ins['targets']
  if 'music' not in targets or len(targets)==1:
   expanded.append({**ins,'source_index':source_index,'clause_index':1});continue
  clauses=[x.strip() for x in re.split(r'[,;\n]+|(?<=고)\s+(?=(?:배경음악|음악|환경음|효과음|대사|음성|목소리))',ins['text']) if x.strip()]
  if len(clauses)<2:raise AudioError('A3107','mixed music and soundscape constraint requires explicitly separated clauses')
  covered=set()
  for clause_index,clause in enumerate(clauses,1):
   found=[]
   for target,pattern in {'music':r'배경음악|음악|\bmusic\b','ambience':r'환경음|빗소리|\b(?:ambience|rain)\b','effects':r'효과음|발소리|\b(?:effects?|footsteps?)\b','voice':r'목소리|음성|\bvoice\b','dialogue':r'대사|\bdialogue\b'}.items():
    if target in targets and re.search(pattern,clause,re.I):found.append(target)
   if not found or ('music' in found and len(found)>1):raise AudioError('A3107','ambiguous clause: select and separate the target explicitly')
   covered.update(found);expanded.append({'text':clause,'targets':found,'source_index':source_index,'clause_index':clause_index})
  if covered!=set(targets):raise AudioError('A3107','not all selected targets are explicitly associated with a clause')
 return active,inactive,ids,live,used,expanded,inactive_dialogues,inactive_instructions

def _decode(result,expected):
 if not isinstance(result,dict) or result.get('finish_reason')!='stop':raise AudioError('A3102','incomplete response')
 def no_duplicates(pairs):
  obj={}
  for key,value in pairs:
   if key in obj:raise ValueError('duplicate JSON key')
   obj[key]=value
  return obj
 try:obj=json.loads(result.get('text',''),object_pairs_hook=no_duplicates)
 except (ValueError,TypeError) as e:raise AudioError('A3102','invalid JSON') from e
 if not isinstance(obj,dict) or set(obj)-set(expected):raise AudioError('A3102','extra or invalid response keys')
 valid={};errors={}
 for key in expected:
  if key in obj and isinstance(obj[key],str):obj[key]=strip_response_preamble(obj[key])
  if key not in obj or not _nonempty(obj[key]) or obj[key].strip().casefold() in ('n/a','none','null','not applicable'):errors[key]='A3103'
  elif contains_hangul(obj[key]):errors[key]='A3104'
  else:valid[key]=obj[key]
 return valid,errors

def _generate(server,data,on_event=None):
 if not isinstance(data,dict) or ('enabled' in data and type(data['enabled']) is not bool):raise AudioError('A3101','audio enabled state invalid')
 if data.get('enabled',True) is False:
  return {'overall_soundscape':'N/A','non_diegetic_music':'N/A','preserved_input':data,'items':{},'calls':0,'responses':[],'first_failure':None,'diagnostics':[{'stage':'disabled'}],'semantic_review':'required'}
 active,inactive,speakers,dialogs,used,instructions,inactive_dialogues,inactive_instructions=_input(data)
 if data.get('enabled') is True and not active and not dialogs:raise AudioError('A3101','audio enabled but no active input')
 payload=dict(active)
 for sid in sorted(used):
  speaker=speakers[sid]
  if _nonempty(speaker['name']) and contains_hangul(speaker['name']):payload['speaker_name_'+sid]=speaker['name']
  if speaker.get('voice_enabled',True) and _nonempty(speaker['voice_description']):payload['speaker_voice_'+sid]=speaker['voice_description']
 for i,ins in enumerate(instructions,1):payload[f'instruction_{i:03}']=ins['text']
 values={};calls=[];first=None;diagnostics=[]
 def note(event):
  diagnostics.append(event)
  if on_event is not None:on_event(event)
 note({'stage':'input','active':sorted(active),'dialogue_count':len(dialogs),'speaker_count':len(used),'instruction_count':len(instructions)})
 if payload:
  pending=dict(payload)
  for attempt in range(2):
   request=json.dumps(pending,ensure_ascii=False)
   if attempt:request+='\nRepair the listed fields only. Return exactly these keys with nonempty English values.'
   response=server.chat(SYSTEM,request);calls.append(response);note({'stage':'inference','attempt':attempt+1,'fields':sorted(pending),'finish_reason':response.get('finish_reason') if isinstance(response,dict) else None,'seconds':response.get('total_seconds') if isinstance(response,dict) else None})
   try:
    valid,errors=_decode(response,pending);values.update(valid)
    if not errors:break
    reason=next(iter(errors.values()));pending={k:payload[k] for k in errors}
   except AudioError as exc:reason=exc.code
   note({'stage':'validation','attempt':attempt+1,'reason':reason})
   if first is None:first=reason
   if attempt:raise AudioError('A3109','retry failed: '+reason,first=first)
  else:raise AudioError('A3109','retry exhausted',first=first)
 if set(values)!=set(payload):raise AudioError('A3108','incomplete assembly',first=first)
 sound=[];music=[];dialogue_segments=[]
 if 'voice' in active:sound.append('Voice: '+values['voice'])
 for sid in sorted(used):
  speaker=speakers[sid];label=values.get('speaker_name_'+sid,speaker['name']) or sid
  label=sid+' ('+label+')' if label!=sid else sid
  if 'speaker_voice_'+sid in values:sound.append('Voice of '+label+': '+values['speaker_voice_'+sid])
 for d in dialogs:
  if d['speaker_id']:
   sid=d['speaker_id'];speaker=speakers[sid];label=values.get('speaker_name_'+sid,speaker['name']) or sid;label=sid+' ('+label+')' if label!=sid else sid;segment=label+': '+d['text'];sound.append(segment);dialogue_segments.append(segment)
  else:sound.append(d['text']);dialogue_segments.append(d['text'])
 for key in ('ambience','effects'):
  if key in active:sound.append(key.capitalize()+': '+values[key])
 if 'music' in active:music.append(values['music'])
 applied=[]
 for i,ins in enumerate(instructions,1):
  base=f'instruction_{i:03}';targets=ins['targets'];text=values.get(base,values.get(base+'_soundscape'))
  if 'all_audio' in targets:
   if sound:sound.append('All soundscape elements: '+text)
   if music:music.append('All audio, including music: '+text)
  else:
   sound_targets=[]
   for target in targets:
    if target=='music':continue
    if target.startswith('speaker:'):
     sid=target[8:];label=values.get('speaker_name_'+sid,speakers[sid]['name']) or sid;target=sid+' ('+label+')' if label!=sid else sid
    sound_targets.append(target)
   if sound_targets:sound.append('Instruction for '+' and '.join(sound_targets)+': '+text)
   if 'music' in targets:music.append('Music instruction: '+values.get(base+'_music',text))
  applied.extend((i,target) for target in targets)
  if not targets:raise AudioError('A3108','missing instruction')
 ledger=[{'source_index':ins['source_index'],'clause_index':ins['clause_index'],'targets':list(ins['targets']),'translation':values[f'instruction_{i:03}']} for i,ins in enumerate(instructions,1)]
 expected_applied=[(i,target) for i,ins in enumerate(instructions,1) for target in ins['targets']]
 if applied!=expected_applied or len(dialogue_segments)!=len(dialogs):raise AudioError('A3108','assembly ledger mismatch')
 for segment,line in zip(dialogue_segments,dialogs):
  if not (segment==line['text'] if not line['speaker_id'] else segment.endswith(': '+line['text'])):raise AudioError('A3108','dialogue altered')
 if bool(sound)!=bool(dialogs or any(k in active for k in ('voice','ambience','effects'))) or bool(music)!=('music' in active):raise AudioError('A3108','activation mismatch')
 return {'overall_soundscape':'; '.join(sound) if sound else 'N/A','non_diegetic_music':'; '.join(music) if music else 'N/A','items':values,'inactive':inactive,'dialogues':dialogs,'inactive_dialogues':inactive_dialogues,'inactive_instructions':inactive_instructions,'speakers':list(speakers.values()),'applied':applied,'instruction_ledger':ledger,'calls':len(calls),'responses':calls,'first_failure':first,'diagnostics':diagnostics,'semantic_review':'required'}


def generate(server,data,request_id=None,log_event=None):
    """Emit metadata only; request text and spoken content are never logged."""
    from pathlib import Path
    rid=request_id if isinstance(request_id,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,64}',request_id) else None
    model=getattr(server,'verified_model',None)
    def emit(event):
        if log_event is not None:log_event({'request_id':rid,'model':Path(model).name if model else None,**event})
    emit({'stage':'audio_start'})
    try:
        result=_generate(server,data,on_event=emit)
    except AudioError as exc:
        emit({'stage':'audio_error','code':exc.code,'first_failure':exc.first})
        raise
    except Exception as exc:
        emit({'stage':'audio_error','exception_type':type(exc).__name__})
        raise
    emit({'stage':'audio_complete','calls':result.get('calls',0),'semantic_review':'required'})
    return result
