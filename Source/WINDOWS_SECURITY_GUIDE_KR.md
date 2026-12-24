# Windows 실행 차단 안내

BABEL의 이번 내부 시험용 실행 파일은 디지털 서명이 없습니다. 파일을 받은 경로가 개발자가 안내한 경로인지 확인하고, 배포 ZIP과 실행 파일의 SHA-256을 제공된 값과 비교하세요. 탐지 경고가 있는 경우 실행하지 말고 개발자 또는 조직 관리자에게 알려 주세요. SHA-256 일치는 파일이 안내된 파일과 동일하다는 뜻이며 파일의 안전성을 보증하지는 않습니다.

## SmartScreen 경고

Microsoft Defender SmartScreen은 다운로드 파일의 평판과 알려진 위험을 평가하며, 알려지지 않은 앱에 경고를 표시할 수 있습니다. 화면의 차단 사유를 확인하고 파일 출처와 해시를 검증하세요. 조직의 PC라면 관리자에게 문의하세요. 악성코드나 원치 않는 앱으로 탐지됐다면 단순한 미서명 경고와 구분하여 개발자에게 보고하세요.

## Smart App Control 차단

Smart App Control은 Windows 11에서 별도로 앱의 신뢰성과 서명을 판단합니다. Microsoft에 따르면 개별 앱에 대한 우회 허용 기능은 없습니다. 차단됐다면 보안 설정을 변경하지 말고 개발자에게 알려 주세요. 서명된 정식 배포본이나 Microsoft의 확인을 기다리는 방법을 권장합니다. 관리형 PC는 조직 관리자에게 문의하세요.

## 해시 확인

PowerShell에서 `Get-FileHash -Algorithm SHA256 -LiteralPath "압축을 푼 폴더\BPM.exe"`를 실행하고 보고서에 기재된 EXE SHA-256과 비교합니다. 서로 다르면 실행하지 말고 개발자에게 연락하세요.

참고: [Microsoft Smart App Control FAQ](https://support.microsoft.com/en-gb/windows/security/threat-malware-protection/smart-app-control-frequently-asked-questions?pubDate=20261001), [Microsoft 앱 및 브라우저 제어](https://support.microsoft.com/en-gb/windows/security/windows-security/app-browser-control-in-the-windows-security-app?nochrome=true), [Microsoft 보호 기록](https://support.microsoft.com/en-us/windows/security/windows-security/protection-history-in-the-windows-security-app).
