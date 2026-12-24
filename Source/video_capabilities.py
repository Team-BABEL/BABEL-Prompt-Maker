"""Capability decisions for explicitly selected, documented video pipelines."""
PATHS={
 "wan_video": {"unknown":("미지정 · 공통 시각",False,False),"wan_cfg":("Wan 2.1/2.2 · 일반 CFG",False,True),"wan_lightning":("Wan Lightning · CFG 1",False,False),"wan_service_av":("Wan 2.6/2.7 · AV 지원 서비스",True,True)},
 "ltx_video": {"unknown":("미지정 · 공통 시각",False,False),"ltx09_cfg":("LTX 0.9 · 일반 CFG",False,True),"ltx_dev":("LTX 2/2.3 Dev · guided",True,True),"ltx25_cfg":("LTX 2.5 · 일반 CFG",True,True),"ltx_distilled":("LTX 2 · Distilled",True,False),"ltx_api":("LTX 비동기 API · AV",True,False)}}
def capability(generator,options):
    key=(options or {}).get("video_pipeline","unknown")
    table=PATHS.get(generator,{})
    if key not in table:raise ValueError("선택한 영상 파이프라인이 모델과 일치하지 않습니다.")
    _,audio,negative=table[key]
    return {"pipeline":key,"audio":audio,"negative":negative}
