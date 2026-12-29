<div align="center">

# BABEL Prompt Maker

**Think Simply. Easy Write. Easy Copy.**

*Developed by Team BABEL*

[English](README.en.md) · [사용자 가이드](USER_GUIDE.md) · [다운로드](https://github.com/Team-BABEL/BABEL-Prompt-Maker/releases) · [문제 제보](https://github.com/Team-BABEL/BABEL-Prompt-Maker/issues)

![Version](https://img.shields.io/badge/version-2.2.1-blue)
![Platform](https://img.shields.io/badge/platform-Windows-0078D6)
![Inference](https://img.shields.io/badge/local_AI-CPU--first-success)
![License](https://img.shields.io/badge/license-GPL--3.0-orange)

</div>

![BABEL Prompt Maker](docs/assets/n2p.png)

---

## BABEL이란?

**BABEL Prompt Maker**는 생성형 AI의 접근성을 높이기 위해 개발된 로컬 AI 기반 프롬프트 작성 보조 프로그램입니다.

특히 비영어권 사용자가 자신의 아이디어와 창작 의도를 이미지, 영상, 오디오 생성 모델에 적합한 프롬프트로 표현할 수 있도록 돕습니다.

BABEL은 사용자를 대신해 창작 방향을 결정하거나 정답으로서의 프롬프트를 제공하는 것을 목표로 하지 않습니다. 프롬프트 작성 과정을 쉽고 편리하게 만들고, 사용자가 스스로 프롬프트 작성 능력을 발전시킬 수 있도록 돕습니다.

> 창작의 주체는 사용자이며, BABEL은 그 창작을 돕는 도구입니다.

## BABEL의 개발 배경

생성형 AI는 다양한 창작 가능성을 제공하지만, 이를 활용하는 과정에서 여러 진입장벽이 존재합니다.

- 영어 능력
- 복잡한 프롬프트 엔지니어링
- 생성 모델별 프롬프트 작성 규칙
- 반복적인 번역 및 형식 변환
- 클라우드 AI 구독료 및 사용량 제한
- 제한적인 하드웨어 자원

BABEL은 사용자의 창의성과 판단을 대체하지 않으면서 이러한 장벽을 줄이기 위해 개발되었습니다.

언어 능력이나 기술적 지식이 사용자의 창작 가능성을 제한해서는 안 된다고 생각합니다.

## 주요 기능

### Natural Language to Prompt — N2P
자연어로 작성한 설명을 선택한 생성 모델에 적합한 프롬프트로 변환합니다. 복잡한 프롬프트 작성 규칙보다 자신이 무엇을 만들고 싶은지에 집중할 수 있습니다.

### Prompt to Prompt — P2P
기존 프롬프트를 대상 생성 모델의 특성과 작성 규칙에 맞게 재구성합니다. 기존 창작 의도를 유지하면서 대상 모델과의 호환성을 개선합니다.

### 생성 모델별 프로파일
생성형 AI 모델마다 서로 다른 프롬프트 작성 방식이 존재합니다. BABEL은 전용 프로파일을 통해 대상 모델의 특성과 작성 규칙을 반영합니다.

### 다양한 생성 매체 지원
BABEL은 다음과 같은 생성형 AI 작업을 위한 프롬프트 작성 환경을 제공합니다.
- 이미지 생성
- 영상 생성
- 오디오 생성

지원 모델과 작업 방식은 전용 프로파일을 통해 관리됩니다.

### 프롬프트 보관함
작성한 프롬프트를 저장하고 관리하며 재사용할 수 있습니다. 반복 작업을 줄이고 자신만의 창작 자료를 축적할 수 있습니다.

### 트리거 관리
자주 사용하는 트리거 단어와 표현을 관리하여 프롬프트 작성 과정의 편의성을 높입니다.

### 로컬 AI 처리
프롬프트 처리 과정은 사용자의 PC에서 이루어집니다. 핵심 프롬프트 변환 기능을 사용하기 위해 외부 LLM API나 클라우드 AI 구독이 필요하지 않습니다.

### CPU 중심 설계
BABEL은 CPU 기반 언어 모델 추론을 사용합니다. 이미지 및 영상 생성에 필요한 GPU와 VRAM을 프롬프트 처리에 점유하지 않도록 설계하여 기존 로컬 생성형 AI 작업 환경과 함께 사용할 수 있습니다.

## 생성형 AI 생태계에서의 BABEL

BABEL은 이미지, 영상, 오디오를 직접 생성하는 프로그램이 아닙니다. 범용 AI 챗봇이나 언어 모델 실행기를 대체하는 프로그램도 아닙니다.

BABEL은 사용자와 생성형 AI 모델 사이에 위치하는 전용 **프롬프트 작성 보조 계층**입니다.

```text
  사용자의 아이디어 및 창작 의도
                |
            자연어 입력
                |
                v
         BABEL Prompt Maker
         ------------------
            언어 변환
          프롬프트 구조화
         모델별 작성 규칙 적용
                |
                v
         모델에 적합한 프롬프트
                |
                v
         이미지 / 영상 / 오디오
               생성
```

BABEL은 기존 생성형 AI 생태계를 대체하는 것이 아니라, 더욱 편리하게 활용할 수 있도록 보완하는 프로그램입니다.

## 누구를 위한 프로그램인가요?

- **비영어권 사용자:** 언어 장벽 없이 생성형 AI를 활용하고 싶은 사용자
- **입문자:** 복잡한 프롬프트 엔지니어링을 먼저 배우지 않고 창작을 시작하고 싶은 사용자
- **숙련된 창작자:** 반복적인 번역, 형식 변환, 프롬프트 작성 시간을 줄이고 싶은 사용자
- **로컬 AI 사용자:** 창작 데이터와 하드웨어 자원을 직접 관리하고 싶은 사용자
- **독립 창작자:** 외부 AI 서비스의 구독료와 사용량 제한에 의존하지 않는 도구를 원하는 사용자

## 개발 철학

- **창작의 주체는 사용자:** BABEL은 사용자의 창작 의도를 존중합니다. 사용자를 대신해 창작 방향을 결정하는 것이 아니라, 사용자가 원하는 내용을 표현할 수 있도록 돕습니다.
- **복잡함보다 접근성:** 복잡한 기술은 프로그램 내부에서 처리하고, 사용자는 쉽고 편리한 환경에서 작업할 수 있도록 합니다.
- **창작하면서 배우기:** 사용자는 변환된 프롬프트를 검토하고 수정하며, 실제 생성 결과와 비교하는 과정에서 프롬프트 구조와 모델별 표현 방식을 자연스럽게 학습할 수 있습니다.
- **Local First. CPU First.:** 로컬 처리, 효율적인 자원 활용, 기존 생성형 AI 작업 환경과의 공존을 우선합니다.
- **목적 중심 설계:** BABEL은 모든 AI 작업을 수행하는 범용 프로그램이 아니라 프롬프트 작성이라는 특정 목적에 집중합니다. 언어 모델 엔진, 처리 로직, 생성 모델 프로파일, 사용자 인터페이스는 이러한 목적에 맞춰 개발됩니다.

## 기술 구성

| 구성 요소 | 기술 |
| :--- | :--- |
| **지원 플랫폼** | Windows |
| **개발 언어** | Python |
| **사용자 인터페이스** | PySide6 / Qt |
| **로컬 추론 엔진** | llama.cpp |
| **언어 모델 형식** | GGUF |
| **기준 언어 모델** | Qwen3.5-4B-Q8_0 |
| **추론 방식** | CPU 기반 |
| **프로그램 패키징** | PyInstaller |
| **소스 코드 라이선스** | GNU GPL-3.0 |

> 외부 언어 모델과 가중치는 BABEL 설치기에 포함되지 않습니다. 호환되는 GGUF 모델을 직접 확보하고 원본 및 양자화 배포자의 이용 조건을 확인하세요. 모델 라이선스는 BABEL 소스코드의 GPL-3.0과 별도로 적용됩니다.

## 시스템 요구 사항

| 구성 요소 | 최소 사양 | 권장 사양 |
| --- | --- | --- |
| 운영체제 | Windows 10/11 64-bit | Windows 11 64-bit |
| AMD CPU | Ryzen 5 2600 이상 | Ryzen 7 3700X 이상 |
| Intel CPU | Core i7-8700 이상 | Core i7-10700 이상 |
| CPU 명령어 | AVX2 지원 | AVX2 지원 |
| RAM | 16 GB | 32 GB 이상 |
| 여유 저장 공간 | 10 GB | 20 GB 이상 |
| 저장장치 | HDD 또는 SSD | SSD |
| GPU | 필요 없음 | 필요 없음 |

AMD 및 Intel CPU는 각각 동급 이상의 다른 프로세서로 대체할 수 있습니다. AVX2는 BABEL의 공식 최소 지원 기준입니다.

<sub>※ 최소 및 권장 사양은 Team BABEL의 실제 개발·테스트 환경과 CPU 기반 추론 특성을 바탕으로 산정한 기준입니다. 실제 구동 가능한 최저 사양을 의미하지 않으며, 지속적인 호환성 테스트 및 사용자 피드백을 통해 갱신될 예정입니다.<br>
※ 위 시스템 요구 사항은 Qwen3.5-4B-Q8_0 모델을 기준으로 설정되었습니다.<br>
※ 사용하는 언어 모델의 파라미터 규모, 양자화 형식 및 튜닝 방식에 따라 필요한 시스템 자원, 추론 성능 및 결과가 달라질 수 있습니다.<br>
※ 다른 생성형 AI 프로그램과 동시에 사용할 경우 추가 시스템 메모리가 필요할 수 있습니다.<br>
※ BABEL은 CPU 기반 추론을 사용하므로 별도의 GPU가 필요하지 않습니다.</sub>

## 개발 및 테스트 환경

| 구분 | CPU | GPU | RAM |
| --- | --- | --- | --- |
| 개발 시스템 | AMD Ryzen 7 5800X3D | NVIDIA GeForce RTX 5070 Ti | 64 GB |
| 테스트 시스템 1 | AMD Ryzen 7 7800X3D | NVIDIA GeForce RTX 5070 Ti | 32 GB |
| 테스트 시스템 2 | Intel Core 14th Gen K Series | NVIDIA GeForce RTX 4070 SUPER | 32 GB |
| 테스트 시스템 3 | AMD Ryzen 7 9800X3D | NVIDIA GeForce RTX 5090 | 128 GB |
| 테스트 시스템 4 | AMD Ryzen 9 9950X3D | NVIDIA GeForce RTX 4090 | 96 GB |

<sub>※ 위 목록은 Team BABEL의 실제 개발 및 테스트에 사용된 시스템 환경입니다.<br>
※ GPU는 각 테스트 시스템의 구성 요소이며, BABEL의 언어 모델 추론에는 사용되지 않습니다.<br>
※ 개발 및 테스트 환경은 최소·권장 사양과 별개이며, BABEL을 사용하기 위해 위와 같은 고사양 시스템이 필요한 것은 아닙니다.</sub>

## 설치 및 초기 설정

1. [GitHub Releases](https://github.com/Team-BABEL/BABEL-Prompt-Maker/releases)에서 필수 설치기 `BABEL_Setup_2.2.1.exe`를 다운로드하여 빈 폴더에 설치합니다. `SHA256SUMS.txt` 다운로드와 무결성 검증은 선택 사항입니다.
2. 권장 모델 [Qwen3.5-4B-GGUF](https://huggingface.co/lmstudio-community/Qwen3.5-4B-GGUF) 페이지에서 `Qwen3.5-4B-Q8_0.gguf`를 별도로 다운로드합니다. 모델은 설치기에 포함되지 않습니다.
3. BABEL의 **설정**에서 모델이 저장된 폴더와 **사용 모델**을 선택하고 **설정 적용**을 누릅니다. 실행 중인 엔진의 모델을 바꾸려면 먼저 엔진을 중지합니다.
4. **OFFLINE** 버튼으로 로컬 엔진을 시작하고 **ONLINE** 상태에서 생성 모델과 프로파일을 선택해 프롬프트를 작성합니다.

개발과 성능 테스트는 Qwen3.5-4B-Q8_0을 기준으로 진행되었습니다. 링크된 배포본이 과거 테스트 파일과 동일하다고 단정하지 않습니다. 호환성 테스트를 통과한 모델은 Qwen3.5-9B Q8_0, Gemma 4 E4B Q8_0, Gemma 4 12B Q4_K_M입니다. 파인튜닝·양자화·배포본 등에 따라 결과가 달라질 수 있습니다. 전체 모델 목록, 단계별 설치 및 선택적 체크섬 검증은 [사용자 가이드](USER_GUIDE.md#1-설치와-준비)를 참고하세요.

## 현재 버전

**BABEL Prompt Maker 2.2.1**

2.2.1은 BABEL의 GitHub 공개 오픈소스 개발이 시작되는 버전입니다. BABEL은 GitHub 공개 이전부터 개발, 테스트, 외부 사용자 배포 및 유지보수가 이루어진 프로젝트입니다.

## 개발 로드맵

BABEL은 두 가지 개발 방향을 중심으로 지속적인 개발을 진행합니다.

### BABEL — 제품 개발
- 비영어권 언어 지원 확대
- 신규 생성형 AI 모델 프로파일 추가
- 검증된 언어 모델의 접근성 개선
- 프롬프트 작성 및 보관함 기능 개선
- 성능 및 호환성 개선
- 커뮤니티 피드백 기반 기능 개발
- 지속적인 유지보수 및 버그 수정

### BABEL Next GEN — 연구개발
BABEL Next GEN은 차세대 프롬프트 작성 기술을 연구하기 위한 독립적인 연구개발 프로젝트입니다.

- 차세대 로컬 언어 모델
- Thinking 기반 프롬프트 처리
- 멀티모달 처리
- Image-to-Prompt
- Mistral 등 새로운 언어 모델 아키텍처
- CPU 추론 최적화

연구 및 실험 기술은 실용성과 성능을 검증한 후 BABEL 제품에 반영하는 것을 검토합니다.

## 커뮤니티 및 프로젝트 기여

사용법과 설치 질문은 [토론](https://github.com/Team-BABEL/BABEL-Prompt-Maker/discussions)을 이용해 주세요. 오류, 구체적인 개선 요청과 언어 모델·하드웨어 호환성 제보는 [전용 이슈 양식](https://github.com/Team-BABEL/BABEL-Prompt-Maker/issues/new/choose)을 이용할 수 있습니다. 보안 취약점과 개인정보는 공개 이슈에 게시하지 말고, 로그·스크린샷에서 개인 경로, 사용자 이름, API 키 등 민감한 정보를 제거하세요. 사용자 제보는 공식 호환성 인증과 별개입니다.


BABEL은 다양한 형태의 커뮤니티 참여를 환영합니다.

- 버그 제보
- 기능 개선 제안
- 하드웨어 호환성 보고
- 언어 지원 개선
- 생성 모델 프로파일 개선
- 문서 작성
- 테스트 및 기술적 기여

문제 제보와 개선 제안은 [GitHub Issues](https://github.com/Team-BABEL/BABEL-Prompt-Maker/issues)를 이용해 주세요.

## 라이선스

BABEL의 소스 코드는 **GNU General Public License v3.0 (GPL-3.0)** 라이선스에 따라 제공됩니다.

외부 구성 요소 및 AI 모델은 각각의 라이선스를 따릅니다. Team BABEL 브랜드, BABEL 제품 로고 및 아이콘, 벨리아 테마 리소스에는 별도의 브랜드 보호 정책이 적용됩니다.

자세한 내용은 저장소 내 라이선스 문서 및 제3자 고지를 참고해 주세요.

## Team BABEL 소개

Team BABEL은 생성형 AI 생태계의 접근성과 사용성을 개선하는 독립 개발팀입니다.

언어, 기술적 복잡성, 하드웨어의 제약이 사용자의 창작 가능성을 불필요하게 제한해서는 안 된다고 생각합니다.

---

<div align="center">

**Beyond the Limits of Prompt Engineering.**

*BABEL Prompt Maker — Think Simply. Easy Write. Easy Copy.*  
*Developed by Team BABEL.*

</div>

[Philosophy](PHILOSOPHY.md) · [Roadmap](ROADMAP.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [개발 연대기](HISTORY.md) · [License](LICENSE) · [Brand notice](BRAND_NOTICE.txt)
