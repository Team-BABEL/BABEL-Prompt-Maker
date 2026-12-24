"""Shared deterministic natural sorting for saved library entries."""
import re
from datetime import datetime, timezone

def natural(value):
    text=str(value or '').strip().casefold()
    if not text: group=3
    elif text[0].isdigit(): group=0
    elif 'a' <= text[0] <= 'z': group=1
    elif '\uac00' <= text[0] <= '\ud7a3': group=2
    else: group=3
    return (group,tuple((0,int(part)) if part.isdigit() else (1,part) for part in re.split(r'(\d+)',text) if part))

def sort_rows(rows,column,descending=False,trigger=False):
    def title(r):return natural(r.get('name' if trigger else 'title',''))
    def date(r):
        try:return datetime.fromisoformat(str(r.get('created_at' if trigger else 'updated_at','')).replace('Z','+00:00')).timestamp()
        except (ValueError,TypeError,OverflowError):return float('-inf')
    def key(r):
        if column=='title':return (title(r),)
        if column=='model':
            from vault_style import model_style
            return (natural(model_style(r.get('model' if trigger else 'generator',''))[0]),title(r))
        if column=='favorite':return (int(bool(r.get('favorite',False))),title(r))
        if column=='kind':return (natural(r.get('category' if trigger else 'modality','')),title(r))
        return (date(r),title(r))
    return sorted(rows,key=key,reverse=descending)
