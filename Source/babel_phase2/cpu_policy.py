"""Thread sizing for a single owned CPU server. Never changes OS affinity."""
from dataclasses import dataclass
import ctypes
import os
import struct


@dataclass(frozen=True)
class Topology:
    logical: int                 # usable logical processors
    physical: int                # usable distinct cores
    fast: int                    # cores in highest efficiency class
    source: str = 'provided'

    @property
    def smt(self):
        return self.logical > self.physical


def _cpu_sets(data, mask, selected):
    """Walk variable-sized SYSTEM_CPU_SET_INFORMATION records."""
    pos = 0
    cores = {}
    logical = 0
    while pos < len(data):
        size, kind = struct.unpack_from('<II', data, pos)
        if size < 8 or pos + size > len(data):
            raise ValueError('invalid CPU set record')
        if kind == 0 and size >= 20:
            ident, group, index, core, _, _, level, flags = struct.unpack_from('<IH6B', data, pos + 8)
            available = not (flags & 2 and not flags & 4)
            if available and (not selected or ident in selected) and (mask is None or mask & (1 << index)):
                cores[group, core] = level
                logical += 1
        pos += size
    if not logical:
        raise ValueError('no usable processor set')
    highest = max(cores.values())
    return Topology(logical, len(cores), sum(level == highest for level in cores.values()), 'windows_cpu_sets')


def detect():
    try:
        count = getattr(os, 'process_cpu_count', os.cpu_count)() or 1
    except (OSError, ValueError, TypeError):
        count = 1
    mask = None
    if os.name == 'nt':
        try:
            lib = ctypes.WinDLL('kernel32', use_last_error=True)
            handle = ctypes.c_void_p(-1)  # current process
            proc, system = ctypes.c_size_t(), ctypes.c_size_t()
            if lib.GetProcessAffinityMask(handle, ctypes.byref(proc), ctypes.byref(system)) and proc.value:
                count = min(count, proc.value.bit_count())
                # On large multi-group machines an unrestricted mask can represent only one group.
                if lib.GetActiveProcessorGroupCount() == 1:
                    mask = proc.value
                elif proc.value != system.value:
                    return Topology(count, min(4, count), min(4, count), 'group_limited')
            n = ctypes.c_uint32()
            lib.GetProcessDefaultCpuSets(handle, None, 0, ctypes.byref(n))
            selected = (ctypes.c_uint32 * n.value)()
            if n.value and not lib.GetProcessDefaultCpuSets(handle, selected, len(selected), ctypes.byref(n)):
                raise OSError('default CPU sets unavailable')
            n.value = 0
            lib.GetSystemCpuSetInformation(None, 0, ctypes.byref(n), handle, 0)
            data = ctypes.create_string_buffer(n.value)
            if lib.GetSystemCpuSetInformation(data, len(data), ctypes.byref(n), handle, 0):
                result = _cpu_sets(data.raw[:n.value], mask, set(selected))
                if result.logical <= count:
                    return result
                return Topology(count, min(count, result.physical), min(count, result.fast), 'limited')
        except (OSError, AttributeError, ValueError, struct.error):
            pass
    elif hasattr(os, 'sched_getaffinity'):
        count = min(count, len(os.sched_getaffinity(0)))
    return Topology(count, min(count, 4), min(count, 4), 'fallback')


def normalize_percent(value):
    if type(value) not in (int, float):
        return 100
    try:
        return max(10, min(100, int(round(float(value) / 5) * 5)))
    except (ValueError, OverflowError):
        return 100


def custom_percent(config, topology=None):
    if 'allocation_percent' in config:
        return normalize_percent(config['allocation_percent'])
    if config.get('mode') == 'custom' and 'decode' in config and 'prefill' in config:
        cap = max(1, (topology or detect()).logical)
        return normalize_percent(max(config['decode'], config['prefill']) * 100 / cap)
    return 100


def validate_cpu(config):
    if not isinstance(config, dict):
        raise ValueError('CPU 설정은 객체여야 합니다.')
    mode = config.get('mode', 'auto')
    if mode not in ('auto', 'low', 'custom'):
        raise ValueError('지원하지 않는 CPU 모드입니다.')
    keys = set(config)
    if keys <= {'mode', 'allocation_percent'} and (mode != 'custom' or 'allocation_percent' in config):
        if 'allocation_percent' in config and (type(config['allocation_percent']) is not int or not 10 <= config['allocation_percent'] <= 100 or config['allocation_percent'] % 5):
            raise ValueError('CPU 할당 비율은 10~100의 5 단위 정수여야 합니다.')
    elif mode == 'custom' and keys == {'mode', 'decode', 'prefill'}:
        if any(type(config[k]) is not int or not 1 <= config[k] <= 256 for k in ('decode', 'prefill')):
            raise ValueError('사용자 지정 스레드 수는 1~256의 정수여야 합니다.')
    else:
        raise ValueError('잘못된 CPU 설정입니다.')
    return mode


def allocate(config, topology=None):
    mode = validate_cpu(config)
    topo = topology or detect()
    cap = max(1, topo.logical)
    if mode == 'custom':
        if 'allocation_percent' in config:
            count = max(1, min(cap, round(cap * config['allocation_percent'] / 100)))
            return count, count
        return min(cap, config['decode']), min(cap, config['prefill'])
    if mode == 'low':
        return min(4, cap), min(4, cap)
    # No pinning. Use physical cores as a prefill bound, leave headroom on hybrid systems.
    cores = min(cap, topo.physical)
    if topo.fast < cores:
        cores = min(cores, max(4, topo.fast))
    return min(6, cores), min(8, cores)

