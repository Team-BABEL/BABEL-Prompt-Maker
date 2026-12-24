"""Read GGUF metadata without loading tensors or copying model files."""
import json, struct, sys
from pathlib import Path

SIZES = {0:('B',1),1:('b',1),2:('H',2),3:('h',2),4:('I',4),5:('i',4),6:('f',4),7:('?',1),10:('Q',8),11:('q',8),12:('d',8)}
def number(f, fmt):
    size=struct.calcsize('<'+fmt); data=f.read(size)
    if len(data)!=size: raise ValueError('truncated GGUF metadata')
    return struct.unpack('<'+fmt,data)[0]
def string(f):
    n=number(f,'Q')
    if n>64*1024*1024: raise ValueError('invalid GGUF string length')
    data=f.read(n)
    if len(data)!=n: raise ValueError('truncated GGUF string')
    return data.decode('utf-8')
def value(f,t,keep=True):
    if t in SIZES: return number(f,SIZES[t][0])
    if t==8: return string(f)
    if t==9:
        subtype=number(f,'I'); n=number(f,'Q')
        if n>10000000: raise ValueError('invalid GGUF array length')
        if subtype in SIZES:
            f.seek(n*SIZES[subtype][1],1)
        else:
            for _ in range(n): value(f,subtype,False)
        return {'array_type':subtype,'length':n}
    raise ValueError('unknown GGUF type '+str(t))
def inspect(path):
    with open(path,'rb') as f:
        if f.read(4)!=b'GGUF': raise ValueError('not GGUF')
        version=number(f,'I'); tensors=number(f,'Q'); count=number(f,'Q')
        if version not in (2,3) or count>100000: raise ValueError('unsupported GGUF header')
        metadata={}
        for _ in range(count):
            key=string(f); t=number(f,'I'); v=value(f,t)
            if key.startswith('general.') or key.startswith('tokenizer.ggml.') and (not isinstance(v,dict) or key.endswith('tokens')) or key.startswith('tokenizer.chat_template'):
                metadata[key]=v
        return {'path':str(path),'size_bytes':Path(path).stat().st_size,'version':version,'tensor_count':tensors,'metadata':metadata}
if __name__=='__main__':
    results=[]
    for path in sys.argv[1:]:
        try: results.append(inspect(path))
        except Exception as exc: results.append({'path':path,'error':str(exc)})
    print(json.dumps(results,ensure_ascii=False,indent=2))
