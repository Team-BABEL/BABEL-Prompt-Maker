"""Architecture policy, independent of the target-generation profiles.

The GGUF template and tokenizer remain authoritative. Conservative defaults
are deliberately equal until comparative quality measurements justify changes.
"""
from dataclasses import dataclass
from inspect_gguf_phase1 import inspect

class ModelArchitectureError(ValueError): pass

@dataclass(frozen=True)
class ModelAdapter:
    family: str
    temperature: float = 0
    seed: int = 42
    context: int = 4096
    size_label: str = ''
    def messages(self, system, user):
        return [{'role':'system','content':system},{'role':'user','content':user}]
    def sampling(self):
        return {'temperature':self.temperature,'seed':self.seed}

class QwenAdapter(ModelAdapter): pass
class GemmaAdapter(ModelAdapter): pass
class MistralAdapter(ModelAdapter): pass

def adapter_for_model(path):
    try: metadata=inspect(path)['metadata']
    except (OSError,ValueError,UnicodeError,OverflowError) as exc:
        raise ModelArchitectureError('GGUF 메타데이터를 읽을 수 없습니다: '+str(exc)) from exc
    architecture=metadata.get('general.architecture')
    families={'qwen3':QwenAdapter,'qwen35':QwenAdapter,'gemma4':GemmaAdapter,'mistral3':MistralAdapter}
    cls=families.get(architecture)
    if cls is None: cls=ModelAdapter
    # Preserve the legacy runtime's Qwen fallback for older GGUFs without a
    # bundled template. Other families require an explicitly supplied template.
    return cls(architecture or 'unknown',size_label=str(metadata.get('general.size_label') or ''))

def officially_supported(path, generator=None):
    metadata=inspect(path)['metadata']; arch=metadata.get('general.architecture')
    if arch in ('qwen3','qwen35'): return True
    return (arch=='gemma4' and metadata.get('general.basename')=='gemma-4-E4B-it-OBLITERATED' and metadata.get('general.file_type')==7 and generator!='minimax_h3')
