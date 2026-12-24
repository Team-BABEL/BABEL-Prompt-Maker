"""User-provided preset data and conservative deterministic prompt assembly."""
import json,re
from pathlib import Path
from babel_paths import ROOT

class PresetError(ValueError):pass

def load_presets(root=ROOT):
 result={}
 for kind in ('positive','negative'):
  path=Path(root)/'presets'/(kind+'_presets.json')
  try:data=json.loads(path.read_text(encoding='utf-8-sig'))
  except (OSError,ValueError) as exc:raise PresetError(f'프리셋 파일 오류: {path}: {exc}') from exc
  if not isinstance(data,dict) or data.get('kind')!=kind or data.get('default_id')!='none' or not isinstance(data.get('presets'),list):raise PresetError(f'프리셋 스키마 오류: {path}')
  ids=set()
  for preset in data['presets']:
   if not isinstance(preset,dict):raise PresetError(f'프리셋 항목 오류: {path}')
   ident=preset.get('id');fragments=preset.get('fragments')
   if not isinstance(ident,str) or not ident or ident in ids or not isinstance(preset.get('name_ko'),str) or not isinstance(preset.get('description_ko'),str) or not isinstance(fragments,list):raise PresetError(f'프리셋 항목 오류: {path}')
   ids.add(ident);fragment_ids=set()
   for f in fragments:
    if not isinstance(f,dict) or not isinstance(f.get('id'),str) or f['id'] in fragment_ids or f.get('condition') not in ('always','person') or not isinstance(f.get('tags'),list) or not all(isinstance(t,str) and t for t in f['tags']) or not isinstance(f.get('natural_language'),str):raise PresetError(f'프리셋 조각 오류: {ident}')
    fragment_ids.add(f['id'])
  if 'none' not in ids or next(p for p in data['presets'] if p['id']=='none')['fragments']:raise PresetError(f'미적용 프리셋 오류: {path}')
  for p in data['presets']:
   refs=p.get('derived_from',[])
   if not isinstance(refs,list) or not all(isinstance(x,str) and x in ids for x in refs):raise PresetError(f'프리셋 참조 오류: {p["id"]}')
  result[kind]=data['presets']
 return result

def person_present(source):
 """Only assert a person for explicit, non-negated human references."""
 text=source.casefold()
 if re.search(r'(사람|인물|인간|여성|남성|여자|남자|소녀|소년)\s*(?:이|가|은|는|도)?\s*(?:없는|없음|없다|없고|제외)',text) or re.search(r'\b(?:no|without)\s+(?:any\s+)?(?:people|person|humans?|women|men|children)\b',text):return False
 if re.search(r'인형|마네킹|동상|조각상|mannequin|statue|doll',text):return False
 return bool(re.search(r'사람|인물|인간|여성|남성|여자|남자|소녀|소년|아이들|어린이|노인|아기|배우|모델이|모델은|인물사진|인물 사진|\b(?:person|people|woman|women|man|men|child|children|boy|girl|adult|human|actor|actress)\b',text))

def assemble(base,preset,form='natural',person=False,source='',kind='positive',positive=''):
 """Preserve user text and discard only identifiable conflicting expressions."""
 if not preset or preset.get('id')=='none':return base
 explicit=source.casefold();style=any(x in explicit for x in ('애니','만화','일러스트','수채화','유화','픽셀','anime','cartoon','illustration','painting'))
 anime=any(x in explicit for x in ('애니','만화','일러스트','anime','cartoon','illustration'))
 photo=any(x in explicit for x in ('실사','사진','photoreal','photo'))
 def conflicts(tag):
  t=tag.casefold()
  if kind=='negative':
   if re.search(r'(?<!\w)'+re.escape(t)+r'(?!\w)',positive,re.I):return True
   if anime and t in ('anime','manga','cartoon','illustration','cel shading','line art'):return True
   if photo and t in ('photorealistic','hyperrealistic','live-action','real-life photography','photographic rendering'):return True
   return False
  if style and any(x in t for x in ('photograph','photorealistic','film still')):return True
  if any(x in explicit for x in ('흑백','black and white','monochrome')) and any(x in t for x in ('color rendition','color grading')):return True
  if any(x in explicit for x in ('조명','lighting','불빛')) and any(x in t for x in ('lighting','available light')):return True
  if any(x in explicit for x in ('구도','composition')) and 'composition' in t:return True
  if any(x in explicit for x in ('노출','exposure')) and 'exposure' in t:return True
  if any(x in explicit for x in ('강한 보정','과도한 보정','heavy retouch')) and ('minimal post-processing' in t or 'unprocessed' in t):return True
  return False
 values=[]
 for fragment in preset['fragments']:
  if fragment['condition']=='person' and not person:continue
  tags=fragment['tags'];kept=[t for t in tags if not conflicts(t)]
  if form=='tags':values.extend(kept)
  elif len(kept)==len(tags):values.append(fragment['natural_language'])
  elif kept:values.append(', '.join(kept))
 existing={x.strip().casefold().rstrip('.') for x in re.split(r'[,\n]' if form=='tags' else r'(?<=\.)\s+',base) if x.strip()};added=[]
 for value in values:
  key=value.strip().casefold().rstrip('.')
  if key and key not in existing:existing.add(key);added.append(value.strip())
 if not added:return base
 sep=', ' if form=='tags' or kind=='negative' else ' '
 return base+('' if not base else sep)+sep.join(added)


def assemble_negative_presets(base, presets, form='natural', person=False, source='', positive=''):
 """Combine fragments once, reusing expression-level conflict rules."""
 fragments=[];seen={re.sub(r'^(?:and|or)\s+', '',x.strip().casefold()).rstrip('.') for x in re.split(r'[,\n]',base) if x.strip()}
 for preset in presets:
  if not preset:continue
  for fragment in preset['fragments']:
   if fragment['condition']=='person' and not person:continue
   tags=[t for t in fragment['tags'] if t.casefold() not in seen]
   if not tags:continue
   seen.update(t.casefold() for t in tags)
   copy=dict(fragment,tags=tags)
   if len(tags)!=len(fragment['tags']):copy['natural_language']=', '.join(tags)
   fragments.append(copy)
 return assemble(base,{'id':'combined','fragments':fragments},form,person,source,'negative',positive)
