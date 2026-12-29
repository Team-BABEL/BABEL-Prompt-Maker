<div align="center">

# BABEL Prompt Maker

**Think Simply. Easy Write. Easy Copy.**

*Developed by Team BABEL*

[한국어](README.md) · [User guide](USER_GUIDE.en.md) · [Releases](https://github.com/Team-BABEL/BABEL-Prompt-Maker/releases) · [Report an Issue](https://github.com/Team-BABEL/BABEL-Prompt-Maker/issues)

![Version](https://img.shields.io/badge/version-2.2.1-blue)
![Platform](https://img.shields.io/badge/platform-Windows-0078D6)
![Inference](https://img.shields.io/badge/local_AI-CPU--first-success)
![License](https://img.shields.io/badge/license-GPL--3.0-orange)

</div>

![BABEL Prompt Maker](docs/assets/n2p.png)

---

## What is BABEL?

**BABEL Prompt Maker** is a local AI-powered prompt authoring assistant designed to make generative AI more accessible, particularly for non-English-speaking users.

BABEL helps users transform their natural language input into structured, model-specific prompts for image, video, and audio generation.

BABEL does not aim to decide the user’s creative direction or provide a single correct prompt. It makes prompt authoring easier and helps users develop their own prompt-writing skills.

> Your ideas. Your creativity. BABEL helps you express them.

## Why BABEL?

Generative AI offers enormous creative possibilities, but accessing those possibilities often requires users to overcome several barriers:

- English language proficiency
- Complex prompt engineering techniques
- Model-specific prompt structures
- Repetitive translation and formatting
- Cloud AI subscriptions and usage limits
- Limited hardware resources

BABEL was created to reduce these barriers without replacing the user's creativity or judgment.

We believe that the ability to express an idea should not be limited by language proficiency or technical knowledge.

## Key Features

### Natural Language to Prompt — N2P
Transform natural language descriptions into structured prompts suitable for the selected generative AI model. Focus on describing what you want to create rather than learning complex prompt syntax.

### Prompt to Prompt — P2P
Refine and restructure existing prompts according to the characteristics and requirements of the selected model. Preserve the original creative intent while improving compatibility with the target model.

### Model-Specific Profiles
BABEL recognizes that different generative AI models require different prompt structures. Dedicated profiles allow BABEL to apply model-specific prompt authoring rules across supported generation workflows.

### Multi-Media Support
BABEL supports prompt authoring workflows for multiple generative AI media types:
- Image generation
- Video generation
- Audio generation

Supported models and workflows are maintained through dedicated profiles.

### Prompt Archive
Save, organize, and reuse prompts within a dedicated archive. Reduce repetitive work and build a personal collection of reusable creative resources.

### Trigger Management
Manage frequently used trigger words and expressions to streamline prompt authoring workflows.

### Local AI Processing
Prompt processing takes place locally on the user's computer. No cloud AI subscription or external LLM API is required for core prompt conversion.

### CPU-First Architecture
BABEL uses CPU-based language model inference, allowing GPU and VRAM resources to remain available for image and video generation. This design makes BABEL a complementary tool for existing local generative AI workflows.

## Where BABEL Fits

BABEL is not an image, video, or audio generation engine. It is not a general-purpose chatbot or LLM execution platform.

BABEL operates as a dedicated **prompt authoring layer** between the user and generative AI models.

```text
  User's Creative Intent
            |
     Natural Language
            |
            v
    BABEL Prompt Maker
  ----------------------
   Language Conversion
   Prompt Structuring
   Model-Specific Rules
            |
            v
     Model-Specific Prompt
            |
            v
   Image / Video / Audio
    Generation Workflow
```

BABEL complements existing generative AI tools and workflows rather than attempting to replace them.

## Who is BABEL For?

- **Non-English-speaking users** who want to overcome language barriers when working with generative AI.
- **Beginners** who want to start creating without first mastering complex prompt engineering techniques.
- **Experienced creators** who want to reduce repetitive translation, formatting, and prompt conversion work.
- **Local AI users** who want to retain control over their creative data and hardware resources.
- **Independent creators** who prefer tools without recurring cloud AI subscription requirements.

## Development Philosophy

- **Creativity Belongs to the User:** BABEL respects the user's creative intent. It is designed to assist with expression, not to make creative decisions on behalf of the user.
- **Accessibility Before Complexity:** Advanced technology should simplify the user experience rather than introduce unnecessary complexity.
- **Learn While Creating:** Users can review, modify, and compare generated prompts to better understand prompt structures, model-specific expressions, and the relationship between their descriptions and generation results.
- **Local First. CPU First.:** BABEL prioritizes local processing, efficient resource utilization, and coexistence with existing generative AI workflows.
- **Purpose-Built, Not General-Purpose:** BABEL focuses on prompt authoring rather than attempting to perform every possible AI task. Its language model engine, processing logic, model profiles, and user interface are developed with this specific purpose in mind.

## Technical Overview

| Component | Technology |
| :--- | :--- |
| **Platform** | Windows |
| **Application** | Python |
| **User Interface** | PySide6 / Qt |
| **Local Inference** | llama.cpp |
| **Model Format** | GGUF |
| **Reference Language Model** | Qwen3.5-4B-Q8_0 |
| **Inference Architecture** | CPU-based |
| **Application Packaging** | PyInstaller |
| **Source Code License** | GNU GPL-3.0 |

> External language models and weights are not included in the BABEL installer. Obtain a compatible GGUF model yourself and check the original and quantized model distributors’ terms. Model licenses apply separately from the GPL-3.0 license for BABEL source code.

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

## Development and Test Environments

| System | CPU | GPU | RAM |
| --- | --- | --- | --- |
| Development system | AMD Ryzen 7 5800X3D | NVIDIA GeForce RTX 5070 Ti | 64 GB |
| Test system 1 | AMD Ryzen 7 7800X3D | NVIDIA GeForce RTX 5070 Ti | 32 GB |
| Test system 2 | Intel Core 14th Gen K Series | NVIDIA GeForce RTX 4070 SUPER | 32 GB |
| Test system 3 | AMD Ryzen 7 9800X3D | NVIDIA GeForce RTX 5090 | 128 GB |
| Test system 4 | AMD Ryzen 9 9950X3D | NVIDIA GeForce RTX 4090 | 96 GB |

<sub>※ These systems were used by Team BABEL for development and testing.<br>
※ GPUs are components of the listed systems and are not used for BABEL language model inference.<br>
※ Development and test environments are separate from the minimum and recommended requirements; these high-end systems are not required to use BABEL.</sub>

## Installation and initial setup

1. Download the required `BABEL_Setup_2.2.1.exe` from [GitHub Releases](https://github.com/Team-BABEL/BABEL-Prompt-Maker/releases) and install it in an empty folder. Downloading `SHA256SUMS.txt` and verifying integrity are optional.
2. Separately download `Qwen3.5-4B-Q8_0.gguf` from the recommended [Qwen3.5-4B-GGUF](https://huggingface.co/lmstudio-community/Qwen3.5-4B-GGUF) page. The model is not included in the installer.
3. In **Settings (설정)**, select the folder containing the model and the **model in use (사용 모델)**, then press **Apply settings (설정 적용)**. Stop the engine before changing its active model.
4. Start the local engine using **OFFLINE**. When it is **ONLINE**, choose a generation model and profile and begin writing prompts.

Development and performance tests used Qwen3.5-4B-Q8_0 as the baseline. We do not claim the linked distributor's file is identical to the historical test file. Other models that passed compatibility testing are Qwen3.5-9B Q8_0, Gemma 4 E4B Q8_0, and Gemma 4 12B Q4_K_M. Results may vary with fine-tuning, quantization, and distribution. For the full model list, step-by-step instructions, and optional checksum verification, see the [user guide](USER_GUIDE.en.md#1-installation-and-preparation).

## Current Release

**BABEL Prompt Maker 2.2.1**

Version 2.2.1 marks the beginning of BABEL's public open-source development on GitHub. BABEL was already developed, tested, and distributed to external users before its public GitHub release.

## Development Roadmap

BABEL is an actively maintained project with two complementary development tracks.

### BABEL — Product Development
- Expanded support for non-English languages
- Additional generative AI model profiles
- Improved access to validated language models
- Prompt authoring and archive improvements
- Performance and compatibility improvements
- Community-driven feature development
- Continued maintenance and bug fixes

### BABEL Next GEN — Research & Development
BABEL Next GEN is an independent research initiative exploring future prompt authoring technologies.

- Next-generation local language models
- Thinking-based prompt processing
- Multimodal processing
- Image-to-Prompt workflows
- Alternative language model architectures, including Mistral
- CPU inference optimization

Research and experimental technologies will be considered for integration into BABEL after practical validation.

## Community & Contributions

Use [Discussions](https://github.com/Team-BABEL/BABEL-Prompt-Maker/discussions) for installation and usage questions. Use the [issue forms](https://github.com/Team-BABEL/BABEL-Prompt-Maker/issues/new/choose) for bugs, concrete feature requests, and language model or hardware compatibility reports. Do not post security vulnerabilities or personal information in public issues; remove personal paths, usernames, API keys, and other sensitive details from logs and screenshots. Community reports are separate from official compatibility certification.


BABEL welcomes community participation. Contributions may include:

- Bug reports
- Feature suggestions
- Hardware compatibility reports
- Language support improvements
- Generative AI model profile improvements
- Documentation
- Testing and technical contributions

Please use [GitHub Issues](https://github.com/Team-BABEL/BABEL-Prompt-Maker/issues) to report problems or share suggestions.

## License

BABEL's source code is licensed under the **GNU General Public License v3.0 (GPL-3.0)**.  

Third-party components and external AI models remain subject to their respective licenses. Team BABEL branding, BABEL product logos and icons, and Velia theme assets are governed by a separate brand protection policy.

See the repository's license files and third-party notices for further information.

## About Team BABEL

Team BABEL is an independent development team focused on improving accessibility and usability within the generative AI ecosystem.

We believe that language, technical complexity, and hardware limitations should not unnecessarily restrict creative expression.

---

<div align="center">

**Beyond the Limits of Prompt Engineering.**

*BABEL Prompt Maker — Think Simply. Easy Write. Easy Copy.*  
*Developed by Team BABEL.*

</div>

[Philosophy](PHILOSOPHY.en.md) · [Roadmap](ROADMAP.en.md) · [Contributing](CONTRIBUTING.en.md) · [Changelog](CHANGELOG.en.md) · [Development History](HISTORY.en.md) · [License](LICENSE) · [Brand notice](BRAND_NOTICE.txt)
