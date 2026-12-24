# BABEL Prompt Maker 2.2.1 User Guide

[한국어](USER_GUIDE.md) · [README](README.en.md) · [Downloads](https://github.com/Team-BABEL/BABEL-Prompt-Maker/releases)

This guide uses the actual Windows interface of BABEL 2.2.1. BABEL helps write **prompts** for a separate generation tool; it does not itself create images or videos. The target generation model and the installed GGUF language model are different settings. Screenshots show the Korean interface; Korean labels are included below so you can find each control.

## System Requirements

| Component | Minimum Requirements | Recommended Requirements |
| --- | --- | --- |
| Operating system | Windows 10/11 64-bit | Windows 11 64-bit |
| AMD CPU | Ryzen 5 2600 or equivalent or better | Ryzen 7 3700X or equivalent or better |
| Intel CPU | Core i7-8700 or equivalent or better | Core i7-10700 or equivalent or better |
| CPU instructions | AVX2 support | AVX2 support |
| RAM | 16 GB | 32 GB or more |
| Free storage space | 10 GB | 20 GB or more |
| Storage drive | HDD or SSD | SSD |
| GPU | Not required | Not required |

AMD and Intel processors may each be replaced by an equivalent or better processor. AVX2 is BABEL’s official minimum support criterion.

<sub>※ Minimum and recommended requirements are estimates based on Team BABEL’s actual development and test environments and the characteristics of CPU inference. They do not represent the lowest hardware on which BABEL can run and will be updated through ongoing compatibility testing and user feedback.<br>
※ These system requirements are based on the Qwen3.5-4B-Q8_0 model.<br>
※ Resource needs, inference performance, and results may vary with the language model’s parameter count, quantization, and tuning.<br>
※ Using other generative AI programs at the same time may require additional system memory.<br>
※ BABEL uses CPU inference and does not require a separate GPU.</sub>

## 1. Installation and preparation

1. Download the **required** `BABEL_Setup_2.2.1.exe` from [GitHub Releases](https://github.com/Team-BABEL/BABEL-Prompt-Maker/releases). `SHA256SUMS.txt` is **optional**, for checking file integrity.
2. Run the installer, choose an empty installation folder, follow its instructions, and launch BABEL.
3. Separately download `Qwen3.5-4B-Q8_0.gguf` from the recommended model page below. The language model is not included in the installer, and BABEL does not download it automatically.
4. Under **Settings (설정) → Model folder path (모델 폴더 경로)**, select the folder containing the GGUF file, not the file itself.
5. Choose the file under **Model in use (사용 모델)** and press **Apply settings (설정 적용)**. Stop the engine before changing its active model.
6. Return to a generation screen and press **OFFLINE** at the top right to start the local engine. It is ready when it says **ONLINE**.
7. Choose **Image prompts (이미지 프롬프트)** or **Video prompts (영상 프롬프트)**, and select the target **generation model (생성 모델)** and **profile (프로파일)** for your external tool.
8. Enter your request and press **Generate prompt (프롬프트 생성)**. See [N2P](#3-n2p-natural-language-to-prompt) and [P2P](#4-p2p-adapting-an-existing-prompt) for details.

The GGUF language model writes prompt text inside BABEL. The generation model and profile separately select the intended target for that text. External models and weights have their own licenses and distribution terms, separate from BABEL's GPL-3.0; check both the original and quantized model distributors. Memory and storage needs vary with model size. CPU inference is supported and a GPU is not required. See [system requirements](README.en.md#system-requirements).

### Recommended and compatible language models

| Base model | Quantization | Classification |
| --- | --- | --- |
| Qwen3.5-4B | Q8_0 | Reference and recommended model |
| Qwen3.5-9B | Q8_0 | Passed compatibility testing |
| Gemma 4 E4B | Q8_0 | Passed compatibility testing |
| Gemma 4 12B | Q4_K_M | Passed compatibility testing |

The recommended GGUF file is **`Qwen3.5-4B-Q8_0.gguf`**. Open **Files and versions** at [Hugging Face — Qwen3.5-4B-GGUF](https://huggingface.co/lmstudio-community/Qwen3.5-4B-GGUF) and download that file. Files from different distributors may differ even when they have the same name.

※ BABEL development and performance tests used Qwen3.5-4B-Q8_0 as the reference model.

※ The list shows the base model names and quantization formats of models that met Team BABEL's internal compatibility test criteria.

※ Correct operation and prompt conversion quality are not guaranteed for GGUF language models outside the tested list.

※ Even with the same base model, compatibility, performance, and results can vary with fine-tuning, censorship reduction (such as Uncensored, Heretic, or Abliteration), quantization format, and distribution.

### Optional: verify installer integrity

This is not required to install. If you want to verify the file, also download `SHA256SUMS.txt` from Releases. Open PowerShell in the folder containing the installer, run the command below, and compare the hash with the value in the checksum file.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath ".\BABEL_Setup_2.2.1.exe"
```

## 2. Interface overview

![BABEL 2.2.1 image prompt screen](docs/assets/guide/01-main.png)

- Left: **Image prompts (이미지 프롬프트)**, **Video prompts (영상 프롬프트)**, **Prompt library (프롬프트 보관함)**, **Trigger library (트리거 보관함)**, and **Settings (설정)**.
- Center: target **generation model (생성 모델)** and **profile (프로파일)**, work mode, input and generation button.
- Right: generated text and recent results for the current session. Copy results or save them to the library.
- Top: CPU and RAM indicators and local engine state. The model warning in the initial screenshot appears before a model is registered.

## 3. N2P: natural language to prompt

1. Choose **Image prompts (이미지 프롬프트)** or **Video prompts (영상 프롬프트)**.
2. Select a **generation model (생성 모델)** and **profile (프로파일)** appropriate for your external tool. You can begin with `default`.
3. Select **Natural language → prompt (자연어 → 프롬프트 (N2P))** as the work mode and describe your scene, for example `A small cabin in a misty forest, warm morning sunlight`.
4. Make sure the engine is **ONLINE** and press **Generate prompt (프롬프트 생성)**. **Cancel generation (생성 취소)** is available during generation.
5. Check the meaning of the result, then use **Copy prompt (프롬프트 복사)** and paste it into your generation tool. Choose **Save to library (보관함에 저장)** and enter a title to keep it.

![N2P example and result](docs/assets/guide/07-result.png)

Results depend on the input and model. Check for missing or added details and revise the input if needed. **Recent results (current session) (최근 생성 결과 (현재 실행))** are distinct from the library for saved prompts.

## 4. P2P: adapting an existing prompt

![P2P input screen](docs/assets/guide/02-p2p.png)

1. On the image or video screen, choose the target **generation model** and **profile**.
2. Set **Work mode (작업 모드)** to **Prompt → prompt (프롬프트 → 프롬프트 (P2P))**.
3. Check **Source generation model (원본 생성 모델)** and **Source task type (원본 작업 유형)**. If you do not know the source model, the default **Auto (syntax detection only) (자동 (문법만 판별))** is available.
4. Paste the original into the large input field and optionally enter **Additional instructions (추가 지시)** and **Negative (네거티브)**. For example, use `a cabin in a forest` and ask to add morning sunlight.
5. Start the engine, press **Generate prompt (프롬프트 생성)**, and compare the result with the original and your request. The interface says that without a modification request, conversion preserves the original meaning.

![P2P example and converted result](docs/assets/guide/08-p2p-result.png)

## 5. Profiles, presets, and advanced options

The **generation model** is the image or video model where the resulting prompt will be used; the **profile** selects how to write for that target. Choose the appropriate entries and inspect the result. A positive preset is optional.

Expand **Advanced options · Negative / LoRA (고급 옵션 · 네거티브 / LoRA)** below the input to see negative input and presets and a trigger-word field. Negative input is enabled only for supported profiles. A trigger is a particular word or phrase used by a model, LoRA, and so on. Consult that model’s instructions and enter only what you need. BABEL does not supply that model or LoRA file.

## 6. Prompt library

![Prompt library](docs/assets/guide/03-library.png)

Use **Save to library (보관함에 저장)** on a result and give it a title to find it later in **Prompt library (프롬프트 보관함)**. Explore the generated and external prompt tabs and use search and filters. Select an entry to load it into the generation screen, copy it, or delete it. On the external prompt tab, **Direct registration (직접 등록)** accepts a title, model, profile, type, prompt, and negative prompt; **Edit content (내용 수정)** edits an entry. Check before deleting an item.

## 7. Trigger library

![Trigger library](docs/assets/guide/04-triggers.png)

1. Open **Trigger library (트리거 보관함) → Add (추가)**.
2. Enter a title and **trigger text (트리거 원문)**; select the category, trigger type and model classification and add a description as needed, then save. Check that the text suits the model you use.
3. Select an item in the list to edit or delete it.
4. On a generation screen, expand **Advanced options · Negative / LoRA (고급 옵션 · 네거티브 / LoRA)** and use **Select saved list (저장 목록 선택)** to select a saved trigger. You can also type trigger text directly.

## 8. Settings and data management

![Appearance settings](docs/assets/guide/05-appearance.png)

Under **Settings (설정)** you can inspect and change the model and folder, default profile, and result folder. Press **Apply settings (설정 적용)** for model settings. Appearance controls include theme and interface size.

![Data management settings](docs/assets/guide/06-data.png)

Data management offers **Back up user data (사용자 데이터 백업)**, **Restore user data (사용자 데이터 복원)**, and **Import data from an earlier version (이전 버전 데이터 가져오기)**. Restoring replaces current data: keep a separate backup first and review the selected file and on-screen instructions. The interface says it creates a safety backup before restoration. Backups can contain private prompts and settings, so store them securely.

## 9. Troubleshooting and FAQ

- **My model is missing.** Confirm the GGUF file is inside the selected model folder, choose the correct folder and model, and apply settings.
- **E1007: engine is not connected.** Press **OFFLINE** at the top to start it, wait for **ONLINE**, and retry. Also check that the model path is valid.
- **Startup or generation is slow.** Check model size and available computer resources, including other running work. Requirements and speed differ by model.
- **Negative input is disabled.** Check whether the selected profile supports it.
- **Where is the image or video?** BABEL produces prompt text. Copy it into a separate generation tool.
- **The result is not what I intended.** Make the input more specific, check the target model and profile, and try again. Review the output yourself.
- **Is the model also GPL-3.0?** BABEL’s GPL-3.0 license is separate. Check the license of each external model.

The older 1.0.0 quick-start material applies to that earlier version; use this guide for 2.2.1. For additional help, use [Issues](https://github.com/Team-BABEL/BABEL-Prompt-Maker/issues). Remove private paths, prompts, and other sensitive information before reporting an issue.


Use [Discussions](https://github.com/Team-BABEL/BABEL-Prompt-Maker/discussions) for installation and usage questions. Use the [issue forms](https://github.com/Team-BABEL/BABEL-Prompt-Maker/issues/new/choose) for bugs, concrete feature requests, and language model or hardware compatibility reports. Do not post security vulnerabilities or personal information in public issues; remove personal paths, usernames, API keys, and other sensitive details from logs and screenshots. Community reports are separate from official compatibility certification.
