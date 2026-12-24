"""Deterministic output assembly shared independently of inference."""
def append_missing_triggers(prompt,tags):
    occupied=[];missing=[]
    for tag in tags:
        start=0;found=False
        while tag.strip():
            index=prompt.find(tag,start)
            if index<0:break
            end=index+len(tag)
            if all(end<=a or index>=b for a,b in occupied):
                occupied.append((index,end));found=True;break
            start=index+1
        if not found:missing.append(tag)
    return prompt+', '+', '.join(missing) if missing else prompt


def append_video_triggers(prompt,tags):
    """Preserve exact trigger strings; quoted dialogue does not count as insertion."""
    import re
    spans=[m.span() for m in re.finditer(r'"[^"\n]*"|“[^”\n]*”',prompt)]
    occupied=[];missing=[]
    for tag in tags:
        found=False
        for match in re.finditer(re.escape(tag),prompt):
            a,b=match.span()
            if (a and tag[0].isalnum() and (prompt[a-1].isalnum() or prompt[a-1]=='_')):continue
            if b<len(prompt) and tag[-1].isalnum() and (prompt[b].isalnum() or prompt[b]=='_'):continue
            if any(a<end and start<b for start,end in spans+occupied):continue
            occupied.append((a,b));found=True;break
        if not found:missing.append(tag)
    return prompt+', '+', '.join(missing) if missing else prompt
