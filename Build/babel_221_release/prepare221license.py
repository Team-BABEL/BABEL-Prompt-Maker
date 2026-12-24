from pathlib import Path
import shutil,zipfile,hashlib,json
R=Path.cwd();B=R/'build_221license';F=B/'final';C=F/'candidate';P=F/'packaging';P.mkdir(parents=True,exist_ok=False)
oldroot=R.parent/'babel_220_release';bases=[oldroot/'build_220final/final/candidate',R/'build_221v2/final/candidate'];oldpack=R/'build_221v2/final/packaging'
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def files(d):return {p.relative_to(d).as_posix():digest(p) for p in d.rglob('*') if p.is_file() and p.relative_to(d).parts[0] not in ('models','data')}
def ignore(path,names):return [n for n in names if n=='__pycache__' or n.endswith(('.pyc','.gguf')) or n in {'qtvirtualkeyboardplugin.dll','Qt6VirtualKeyboard.dll','Qt6Quick.dll','Qt6Qml.dll','Qt6QmlMeta.dll','Qt6QmlModels.dll','Qt6QmlWorkerScript.dll','qpdf.dll','Qt6Pdf.dll','icuuc.dll','icudt78.dll','qopensslbackend.dll','libssl-3-x64.dll','libcrypto-3-x64.dll'}]
shutil.copytree(B/'dist/BPM',C,ignore=ignore)
for n in ('runtime','generators','resources','licenses','presets','docs'):shutil.copytree(R/n,C/n,ignore=ignore)
for n in ('LICENSE.txt','LICENSE.ko.txt','THIRD_PARTY_NOTICES.txt','README.txt','WINDOWS_SECURITY_GUIDE_KR.md'):
 f=R/n if (R/n).exists() else bases[-1]/n;shutil.copy2(f,C/n)
(C/'PATCH_NOTES').mkdir()
for ext in ('.md','.pdf'):shutil.copy2(R/'PATCH_NOTES'/('BABEL_221_RELEASE_NOTES'+ext),C/'PATCH_NOTES')
(C/'BABEL_MANIFEST.json').write_text(json.dumps(dict(product='BABEL Prompt Maker',version='2.2.1',developer='Team BABEL',runtime='llama.cpp CPU',models_included=False),ensure_ascii=False,indent=2),'utf8')
new=files(C);old=[files(x) for x in bases];payload={n:h for n,h in new.items() if any(x.get(n)!=h for x in old)}
(F/'operating.json').write_text(json.dumps(new,ensure_ascii=False,indent=2),'utf8')
for n in ('recycle.exe','helper.py'):shutil.copy2(oldpack/n,P/n)
shutil.copy2(R/'resources/brand_210/BABEL.ico',P/'setup.ico');shutil.copy2(R/'resources/brand_210/BABEL_01_Square_1x1_Dark.png',P/'ci.png');shutil.copy2(C/'PATCH_NOTES/BABEL_221_RELEASE_NOTES.pdf',P/'notes.pdf')
for n in ('Setup_110.cs','Update_110.cs'):
 s=(oldpack/n).read_text('utf-8-sig').replace('현재 버전\\n2.2.0','현재 버전\\n2.2.0 / 2.2.1')
 (P/n).write_text(s,encoding='utf-8-sig')
helper=(oldpack/'BABEL_update_110.py').read_text('utf8')
(P/'BABEL_update_110.py').write_text(helper,encoding='utf8')
assert not any(n.lower().endswith(('.gguf','.py','.pyc')) for n in new)
for path,contents,prefix in [(P/'payload.zip',payload,''),(F/'payload_full.zip',new,'BABEL_Prompt_Maker_2.2.1/')]:
 with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for n in sorted(contents):z.write(C/n,prefix+n)
  if prefix:
   for d in ('data/','data/settings/','data/library/','data/session_logs/','data/tmp/','models/'):z.writestr(prefix+d,b'')
 with zipfile.ZipFile(path) as z:assert z.testzip() is None
baselines={digest(d/'BPM.exe'):dict(version=('2.2.0' if i==0 else '2.2.1'),files=f) for i,(d,f) in enumerate(zip(bases,old))}
(P/'trusted_110.py').write_text('BASELINES = '+repr(baselines)+'\nPAYLOAD_HASH = '+repr(digest(P/'payload.zip'))+'\nPAYLOAD_FILES = '+repr(payload),'utf8')
print('files',len(new),'changed',len(payload),'baselines',len(baselines),flush=True)
