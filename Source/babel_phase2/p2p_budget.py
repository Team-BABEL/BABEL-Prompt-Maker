"""Per-call limits for conversions. No persistent state or template changes."""
from dataclasses import dataclass, field
import re


@dataclass
class Conversion:
    request: object
    negative: str | None = None
    record: dict = field(default_factory=dict, init=False)

    @property
    def source(self):
        return self.request.source_prompt if self.negative is None else self.negative

    def allowance(self, available, minimum, user_n, count):
        """Plan with the actual source, independently of the cached prefix."""
        from .server import ServerError
        raw = self.source
        target = self.request.target_generator
        legacy = max(minimum, min(1024, 128 + 3 * user_n // 4))
        # Small inputs retain the same minimum without a fourth tokenizer request.
        n = count(raw) if user_n > 128 else None
        if n is not None and n > available:
            raise ServerError(f'E1006: P2P 원문 {n}토큰을 보존할 출력 공간이 부족합니다. 잔여 {available}토큰.')
        if self.negative is not None:
            kind, margin = 'negative', 32
        elif target == 'minimax_h3':
            kind = 'video'
            margin = 96 + 12 * len(re.findall(r'\[Shot\s+\d+\]', raw, re.I))
        elif target == 'qwen_image' and self.request.options.get('qwen_mode') == 'edit':
            kind = 'edit'
            margin = 64 + 4 * len(re.findall(r'\bimage\s*\d+', raw, re.I))
        elif target in {'sdxl', 'pony'}:
            kind, margin = 'tags', 64
        else:
            # Reserve linking words for comma-separated fragments, bounded by source length.
            seps = raw.count(',') + raw.count('，')
            kind = 'fragments' if seps >= 3 else 'prose'
            margin = 64 + min((n or 0) // 2, seps * 3)
        change_n = 0
        if n is not None and self.negative is None and self.request.instructions:
            change_n = count(self.request.instructions)
        wanted = legacy if n is None else max(legacy, n + margin + change_n)
        budget = min(available, wanted)
        self.record.update(kind=kind, user_n=user_n, source_n=n, instruction_n=change_n,
                           legacy=min(available, legacy), available=available, wanted=wanted, budget=budget)
        return budget


class LoopGuard:
    """Only reject sustained verbatim cycles not present in the submitted message."""
    def __init__(self, submitted):
        self.submitted = submitted
        self.tail = ''
        self.pending = 0

    def feed(self, delta, final=False):
        self.tail = (self.tail + delta)[-2048:]
        self.pending += len(delta)
        if not final and self.pending < 32:
            return
        self.pending = 0
        text = self.tail
        if len(text) < 192:
            return
        # Allow short refrains and repeated descriptions across distinct shots.
        for width in range(1, min(512, len(text) // 4) + 1):
            repeats = max(4, (192 + width - 1) // width)
            length = repeats * width
            if length > len(text) or text[-width:] != text[-2*width:-width]:
                continue
            phrase = text[-width:]
            if phrase.strip() and text.endswith(phrase * repeats) and phrase * 2 not in self.submitted:
                from .engine import ValidationError
                raise ValidationError('P2P 반복 출력 감지. 불완전한 결과를 폐기했습니다.', 'E1008')


def verify_conversion(plan, text, usage):
    """Conservative stop checks for long conversions with explicit preservation cues."""
    from .engine import ValidationError
    n = plan.record.get('source_n')
    if plan.negative is None and plan.request.target_generator == 'flux':
        extra = r'(?im)^[ \t]*negative[ _]+(?:request|prompt)[ \t]*:'
        if re.search(extra, text) and not re.search(extra, plan.source):
            raise ValidationError('FLUX 본문에 요청하지 않은 추가 섹션이 생성되었습니다.', 'E1009')
    if not n or n < 256:
        return
    raw = plan.source
    if not text.strip() or text.rstrip().endswith((',', '，', ':', '…')):
        raise ValidationError('P2P 장문 출력이 미완성입니다.', 'E1009')
    if plan.negative is not None:
        return
    instructions = plan.request.instructions or ''
    preserve = re.search(r'(?i)\b(?:verbatim|exact|unchanged|preserve|retain)\b|그대로|보존', instructions)
    if not instructions or preserve:
        # A change instruction may replace a quoted string. Enforce verbatim literals
        # only when no edit was requested or the explicit contract is verbatim.
        changing = re.search(r'(?i)\b(?:change|replace|remove|translate|rename|omit)\b|변경|교체|삭제|번역', instructions)
        if not changing and plan.request.target_generator != 'qwen_image':
            folded = ' '.join(text.split())
            literals = re.findall(r'["“]([^"“”]+)["”]', raw)
            if any(' '.join(q.split()) not in folded for q in literals if q.strip()):
                raise ValidationError('P2P 장문의 인용 문구가 누락되거나 변경되었습니다.', 'E1009')
        out_n = (usage or {}).get('completion_tokens')
        if not instructions and out_n and out_n * 4 < n and re.fullmatch(r'[\x00-\x7f]+', raw):
            raise ValidationError('P2P 장문 출력이 원문보다 지나치게 짧습니다. 누락 여부를 확인하세요.', 'E1009')


def restore_long_flux(prompt, system, request, record):
    """Keep the raw model response intact. Only repair unambiguous conversion artifacts."""
    if request.target_generator != 'flux' or (record.get('source_n') or 0) < 256:
        return prompt
    source = request.source_prompt
    instructions = request.instructions or ''
    if re.search(r'(?i)\bverbatim\b|원문 그대로', instructions):
        # Only reinstate whitespace inside otherwise identical quoted passages.
        originals = {}
        for phrase in re.findall(r'"([^"]+)"', source):
            originals.setdefault(' '.join(phrase.split()), set()).add(phrase)
        def recover(match):
            choices = originals.get(' '.join(match[1].split()), set())
            return '"' + next(iter(choices)) + '"' if len(choices) == 1 else match[0]
        prompt = re.sub(r'"([^"]+)"', recover, prompt)
    # The FLUX template can echo this exact lighting example after a complete
    # scene. Leave uncertain languages, in-body descriptions and requests alone.
    scene = re.sub(r'"[^"]*"', ' ', source)
    supplied = scene + ' ' + instructions
    if ('For natural light only, write "only natural light".' in system
            and supplied.isascii() and source.count(chr(34)) % 2 == 0
            and re.search(r'(?i)\b(lamp|lantern|spotlight|bulb|neon|strobe)s?\b', scene)
            and not re.search(r'(?i)\b(natural|daylight|sun\w*|skylight|moon\w*|outdoor\w*|windows?)\b', supplied)):
        prompt = re.sub(r'(?i), (?:using |with )?only natural light\.$', '.', prompt)
    return prompt


def numbered_flux_system(system, request):
    """Remove examples for unrelated output channels in enumerated image inventories."""
    if request.target_generator != 'flux':
        return system
    headings = re.findall(r'(?m)^[ \t]*\d{1,3}[.):][ \t]+', request.source_prompt)
    if len(headings) < 3:
        return system
    # The normal FLUX instructions also cover a separate negative generation.
    # This call only converts the scene. Never remove the user's own constraints.
    system = system.replace('For a separate negative request, give only explicit exclusions; do not add a prefix.', '')
    system = system.replace('For natural light only, write "only natural light". ', '')
    return system + ('\nWrite the opening scene first, including all global restrictions. '
                     'Write one complete English sentence per numbered item in order, with its own attributes. '
                     'Finish with all closing details and exclusions. Do not repeat the user instructions or add sections.')
