"""Cheap preflight estimates; no model loading or extra inference."""
from pathlib import Path
from resource_monitor import _system_memory

MIB=1024*1024

def assess(model,context=4096,memory_reader=None):
    path=Path(model)
    try:size=path.stat().st_size
    except OSError as exc:raise RuntimeError('모델 파일 크기를 확인할 수 없습니다: '+str(exc)) from exc
    if size<=0:raise RuntimeError('모델 파일이 비어 있습니다: '+path.name)
    try:
        memory=(memory_reader or _system_memory)()
        if not memory or not isinstance(memory.get('total'),int) or not isinstance(memory.get('used'),int):raise ValueError('메모리 정보 없음')
        available=memory['total']-memory['used']
        if available<0:raise ValueError('가용 메모리가 유효하지 않습니다')
    except (OSError,AttributeError,ValueError,TypeError) as exc:raise RuntimeError('시스템 가용 RAM을 확인할 수 없어 서버 시작을 중단했습니다: '+str(exc)) from exc
    if type(context) is not int or context<=0:raise RuntimeError('서버 컨텍스트 설정이 유효하지 않습니다.')
    # Estimate, not a guarantee: mapped model plus runtime allowance and KV
    # allowance proportional to configured context. GGUF architectures differ.
    estimate=size+256*MIB+context*32*1024
    # Only block very low headroom; mapping and OS paging make file size alone
    # unsuitable as a hard lower bound.
    hard_min=max(384*MIB,size//5)
    status='block' if available<hard_min else 'warn' if available<estimate else 'ok'
    return {'status':status,'model':path.name,'file_bytes':size,'context':context,'estimated_bytes':estimate,'hard_min_bytes':hard_min,'available_bytes':available}

def message(result):
    return (f"모델: {result['model']} · 예상 필요 RAM: {result['estimated_bytes']/MIB:.0f} MiB "
            f"· 현재 가용 RAM: {result['available_bytes']/MIB:.0f} MiB (추정치, 컨텍스트 {result['context']})")
