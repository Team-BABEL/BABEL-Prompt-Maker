"""CPU allocation controls using the existing CPU policy."""
from PySide6 import QtCore, QtWidgets
from babel_phase2.cpu_policy import allocate, custom_percent, detect, validate_cpu

MODES = {
    'auto': ('자동', '시스템 사양에 맞춰 CPU 추론 스레드를 자동으로 설정합니다.'),
    'low': ('저부하', '프롬프트 생성에 사용하는 CPU 자원을 제한합니다.'),
    'custom': ('사용자 지정', '논리 프로세서 수를 기준으로 추론 스레드를 조절합니다. 실제 CPU 사용률은 작업에 따라 달라질 수 있습니다.'),
}

class CpuSettings(QtWidgets.QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.window_owner = parent
        self.mode = QtWidgets.QComboBox()
        for value, (label, _) in MODES.items():
            self.mode.addItem(label, value)
        self.description = QtWidgets.QLabel()
        self.status = QtWidgets.QLabel()
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        row = QtWidgets.QHBoxLayout()
        label = QtWidgets.QLabel('CPU 사용 모드')
        label.setBuddy(self.mode)
        row.addWidget(label); row.addWidget(self.mode); row.addStretch()
        layout.addLayout(row)
        self.custom = QtWidgets.QWidget()
        controls = QtWidgets.QHBoxLayout(self.custom)
        controls.setContentsMargins(0, 0, 0, 0)
        controls.addWidget(QtWidgets.QLabel('CPU 추론 스레드 할당'))
        self.slider = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.slider.setMaximumWidth(360); self.slider.setRange(2, 20); self.slider.setSingleStep(1); self.slider.setPageStep(1)
        self.slider.setAccessibleName('CPU 추론 스레드 할당 비율')
        self.slider.setToolTip(MODES['custom'][1])
        controls.addWidget(self.slider, 0)
        self.allocation = QtWidgets.QLabel()
        controls.addWidget(self.allocation); controls.addStretch()
        layout.addWidget(self.custom)
        for label in (self.description, self.status):
            label.setObjectName('minor'); label.setWordWrap(True); layout.addWidget(label)
        self.mode.currentIndexChanged.connect(self.refresh)
        self.slider.valueChanged.connect(self.refresh)
        self.load(parent.config.get('cpu', {}))

    def load(self, config):
        self.topology = detect()
        self.slider.setValue(custom_percent(config, self.topology) // 5)
        self.mode.setCurrentIndex(self.mode.findData(validate_cpu(config)))
        self.refresh()

    def value(self):
        return dict(mode=self.mode.currentData(), allocation_percent=self.slider.value() * 5)

    def refresh(self, *_):
        w = self.window_owner
        value = self.value()
        self.custom.setEnabled(value['mode'] == 'custom')
        self.description.setText(MODES[value['mode']][1])
        preview = allocate(dict(mode='custom', allocation_percent=value['allocation_percent']), self.topology)[0]
        self.allocation.setText(f"{value['allocation_percent']}% · {preview} / {self.topology.logical}" if value['mode']=='custom' else '자동 정책 적용' if value['mode']=='auto' else '저부하 정책 적용')
        d, p = allocate(value, self.topology)
        line = f'선택  Decode {d} / Prefill {p}'
        if getattr(w, '_job_kind', None) == 'server_start' and w.busy:
            line += '   ·   엔진 연결 중'
        elif w.started and hasattr(w.server, 'thread_counts'):
            a, b = w.server.thread_counts
            line += f'   ·   실행 중  {a} / {b}'
            if (a, b) != (d, p): line += '   ·   적용 시 엔진 재시작'
        else:
            line += '   ·   저장 후 엔진 시작 시 적용'
        self.status.setText(line)
