import re, json
LINE=re.compile(r'^\s*(\d+(?:\.\d+)?)\s*[~～–-]\s*(\d+(?:\.\d+)?)\s*초\s*:\s*(\S.*?)\s*$')
def parse(source):
 shots=[]
 for line in source.splitlines():
  if not line.strip():continue
  m=LINE.fullmatch(line)
  if not m:raise ValueError('explicit range and nonempty description required on each line')
  a,b=map(float,m.group(1,2))
  if a>=b or (shots and a<shots[-1]['end']):raise ValueError('invalid or overlapping order')
  shots.append({'start':a,'end':b,'description_ko':m.group(3)})
 if not shots:raise ValueError('no explicit shots')
 return shots
def assemble(shots,translations,sound,music):
 if not isinstance(translations,list) or len(translations)!=len(shots) or any(not isinstance(t,str) or not t.strip() for t in translations):raise ValueError('missing shot translation')
 if not sound.strip() or not music.strip():raise ValueError('missing H3 audio fields')
 if any(re.search(r'\[Shot\s*\d+\]|\n|\d+\s*(?:seconds?|초)',t,re.I) for t in translations):raise ValueError('model supplied structural markup or time')
 fmt=lambda v:format(v,'g')
 v=' '.join(f"[Shot {i}] {fmt(s['start'])}-{fmt(s['end'])} seconds: {t.strip()}" for i,(s,t) in enumerate(zip(shots,translations),1))
 return f'integrated_multimodal_description: {v}\noverall_soundscape: {sound}\nnon_diegetic_music: {music}'
def validate(shots,prompt):
 for i,s in enumerate(shots,1):
  if f"[Shot {i}] {s['start']:g}-{s['end']:g} seconds:" not in prompt:raise ValueError('shot mismatch')
 if re.findall(r'\[Shot\s+(\d+)\]',prompt) != [str(i) for i in range(1,len(shots)+1)]:raise ValueError('shot count or order mismatch')

