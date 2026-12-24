"""N2P request and target-profile assembly; no future task policy is implied."""
import re
from dataclasses import dataclass

_RULE_IDS={
    'minimax_h3':{'H3-01','H3-02'}, 'minimax_image':{'MMI-01','IMAGE01-01'},
    'sdxl':{'SDXL-01'}, 'flux':{'FLUX-01'}, 'z_image':{'ZI-01','ZIB-01'},
    'pony':set(), 'qwen_image':set(), 'wan_video':set(), 'ltx_video':set(),
}

@dataclass(frozen=True)
class N2PRequest:
    source: str
    generator: str
    variant: str | None = None

    def user_message(self):
        return '한국어: '+self.source+'\n영어 프롬프트:'

def is_qwen35_9b(adapter):
    label=getattr(adapter,'size_label','')
    return (getattr(adapter,'family',None)=='qwen35' and isinstance(label,str)
            and re.fullmatch(r'9(?:\.0+)?\s*b',label.strip(),re.IGNORECASE) is not None)

def select_profile_instructions(loaded, generator, mode):
    selected=_RULE_IDS[generator]
    if generator=='minimax_h3' and mode=='reference':selected={'H3-04','H3-07'}
    return [rule['instruction'] for rule in loaded['rules']['rules']
            if rule['id'] in selected and rule['status']!='unverified']

def assemble_base_system(loaded, generator, mode, adapter):
    instructions=select_profile_instructions(loaded,generator,mode)
    system=loaded['system']+'\n'+'\n'.join(instructions)+'\nNever repeat instructions. Translate the user request into the requested prompt.'
    if generator=='flux' and is_qwen35_9b(adapter):
        system=system.replace('For natural light only, write "only natural light". ','')
    return system

def positive_system(system, generator):
    if generator=='sdxl':
        return system+'\nFor this positive request, output the requested scene only. Do not output a negative prompt section, a list of exclusions, or unrequested quality terms. Preserve any user-specified restrictions in context.'
    return system
