<div align="center">

# BABEL Prompt Maker

**Think Simply. Easy Write. Easy Copy.**

*Developed by Team BABEL*

[한국어](README.md) · [Releases](https://github.com/Team-BABEL/BABEL-Prompt-Maker/releases) · [Report an Issue](https://github.com/Team-BABEL/BABEL-Prompt-Maker/issues)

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

Its purpose is not to create the ultimate prompt on behalf of the user. Instead, BABEL makes prompt authoring easier while helping users develop their own prompt-writing skills.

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
     Optimized Prompt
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

> External AI models and model weights are distributed separately and are subject to their respective licenses.

## Installation

1. Visit the [Releases](https://github.com/Team-BABEL/BABEL-Prompt-Maker/releases) page.
2. Download the latest BABEL installer.
3. Run the installer and follow the installation instructions.
4. Obtain a compatible GGUF language model separately.
5. Configure the language model within BABEL.
6. Select a generation profile and begin authoring prompts.

The 2.2.1 installer and SHA-256 checksum are available on the Releases page to users with access to this private repository.

## Current Release

**BABEL Prompt Maker 2.2.1**

Version 2.2.1 marks the beginning of BABEL's public open-source development on GitHub. BABEL was already developed, tested, and distributed to external users before its public GitHub release.

## System Requirements

BABEL is designed for Windows-based local AI environments.

Actual memory requirements and inference performance depend on the selected GGUF model, quantization format, CPU performance, and available system memory. A dedicated GPU is not required for BABEL's core prompt processing.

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

[Philosophy](PHILOSOPHY.en.md) · [Roadmap](ROADMAP.en.md) · [Contributing](CONTRIBUTING.en.md) · [Changelog](CHANGELOG.en.md) · [License](LICENSE) · [Brand notice](BRAND_NOTICE.txt)
