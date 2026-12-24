[한국어](ROADMAP.md) · [README](README.en.md)

<div align="center">

# BABEL — Development Roadmap

**Beyond the Limits of Prompt Engineering.**

*Developed by Team BABEL*

[한국어](ROADMAP.md) · [README](README.en.md) · [Development Philosophy](PHILOSOPHY.en.md)

</div>

---

## Overview

BABEL follows two complementary development tracks:

- **BABEL — Product Development:** Continuous improvement of accessibility, usability, compatibility, and reliability.
- **BABEL Next GEN — Research & Development:** Exploration and validation of next-generation prompt authoring technologies.

This approach allows BABEL to continue improving its existing product while independently exploring new technologies without unnecessarily compromising the stability of established workflows.

```text
                    Team BABEL
                        |
          +-------------+-------------+
          |                           |
        BABEL                  BABEL Next GEN
   Product Development       Research & Development
          |                           |
   Accessibility               Next-Generation LLMs
   Language Support            Thinking Architecture
   Model Profiles              Multimodal Processing
   User Experience             Image-to-Prompt
   Reliability                 Alternative Architectures
          |                           |
          |                    Technical Validation
          |                           |
          +<---- Validated Technology-+
          |
   Continuous Development
```

This roadmap describes development objectives and research directions rather than fixed release commitments.

---

# Track A — BABEL Product Development

## Phase 1 — Open-Source Foundation

**Status: In Progress**

Establish a sustainable foundation for public development and community participation.

- [x] Establish the core application architecture
- [x] Develop local CPU-based inference
- [x] Implement N2P and P2P workflows
- [x] Establish model-specific prompt profiles
- [x] Implement prompt archive and trigger management
- [x] Develop installer and updater components (the 2.2.1 release provides the fresh installer only)
- [x] Conduct external user testing
- [x] Transition the source code to GPL-3.0
- [x] Establish a separate brand protection policy
- [ ] Publish the public GitHub repository
- [ ] Publish the initial open-source release
- [ ] Establish public documentation and project website
- [ ] Establish community feedback and contribution channels

Version 2.2.1 serves as the foundation for BABEL's public open-source development.

## Phase 2 — Local Model Accessibility

**Status: Planned**

Reduce the initial configuration barriers associated with local language models.

### Recommended Model Download

- Provide a curated selection of language models validated by Team BABEL
- Provide model information, quantization formats, and resource requirements
- Provide links to official model repositories
- Simplify compatible GGUF model acquisition
- Provide download progress and status information
- Support model registration after download
- Preserve existing manual model registration

BABEL will continue to respect external model licenses and will not unnecessarily bundle model weights with the application.

The objective is to simplify access to compatible models, not to become a general-purpose model management platform.

## Phase 3 — Global Language Accessibility

**Status: Planned**

Expand BABEL beyond its initial Korean-language foundation.

Language accessibility is a fundamental part of BABEL's mission, not an optional secondary feature.

### Development Objectives

- Expand natural language input support
- Improve multilingual intent preservation
- Validate N2P and P2P conversion across supported languages
- Evaluate language-specific expressions and contextual differences
- Expand multilingual user interface support
- Expand translated documentation and user guides
- Establish language-specific evaluation datasets
- Support community-assisted localization

Additional languages will be introduced according to technical feasibility, conversion quality, user demand, and available validation resources.

The long-term objective is to allow users from different linguistic backgrounds to express their creative intentions without requiring advanced English proficiency.

## Phase 4 — Generative AI Ecosystem Expansion

**Status: Ongoing**

Maintain and expand compatibility with the evolving generative AI ecosystem.

### Image Generation

- Support emerging image generation models
- Maintain existing model profiles
- Improve model-specific prompt conversion rules
- Validate compatibility with updated generation architectures

### Video Generation

- Expand video generation model profiles
- Improve support for different video generation workflows
- Refine motion, temporal, and scene-related prompt structures
- Maintain compatibility with evolving video generation models

### Audio Generation

- Expand audio generation model profiles
- Improve audio-specific prompt structures
- Validate compatibility with emerging audio generation workflows

### Profile Architecture

- Maintain modular model-specific profiles
- Improve profile maintenance and update processes
- Establish repeatable profile validation procedures
- Support community contributions to model compatibility

BABEL will continue to prioritize practical model compatibility rather than increasing the number of supported models without meaningful validation.

## Phase 5 — Reliability, Performance & User Experience

**Status: Ongoing**

Continuously improve the existing application based on practical usage and community feedback.

### Reliability

- Bug fixes and regression prevention
- Hardware and operating system compatibility improvements
- Improved error handling
- Installer and updater maintenance
- Configuration and data preservation improvements

### Performance

- CPU inference optimization
- Memory utilization improvements
- Prompt processing efficiency
- Language model compatibility evaluation
- Reduced unnecessary resource consumption

### User Experience

- Prompt archive improvements
- Trigger management improvements
- Search, filtering, and organization improvements
- Interface accessibility improvements
- High-DPI display compatibility
- Simplified configuration and model setup
- Privacy-related usability improvements

New features will be evaluated according to their practical value and consistency with BABEL's development philosophy.

---

# Track B — BABEL Next GEN

**Status: Research Initiative**

BABEL Next GEN is an independent research and development initiative focused on exploring future prompt authoring technologies.

Next GEN is not a replacement for the existing BABEL application.

Its purpose is to evaluate emerging technologies in an isolated research environment and identify improvements that can provide meaningful benefits to future versions of BABEL.

## Research 01 — Next-Generation Language Models

Evaluate emerging local language models for specialized prompt authoring tasks.

### Research Objectives

- Evaluate future Qwen model generations, including Qwen4 when suitable models become available
- Prioritize model sizes suitable for practical local CPU inference
- Compare conversion accuracy against the established reference model
- Evaluate multilingual comprehension and intent preservation
- Evaluate quantization formats
- Measure inference speed and memory requirements
- Assess compatibility with the existing inference architecture

The existing Qwen3.5-4B-Q8_0 reference model serves as an established comparison baseline.

Model size alone will not determine adoption.

New models must demonstrate meaningful improvements in practical prompt authoring performance.

## Research 02 — Thinking Architecture

Investigate reasoning-assisted prompt processing.

### Research Objectives

- Improve interpretation of complex user descriptions
- Evaluate reasoning-assisted intent preservation
- Investigate model-specific prompt planning
- Separate internal reasoning from final prompt output
- Minimize unnecessary reasoning tokens
- Evaluate processing latency and CPU resource requirements
- Compare reasoning-assisted conversion against direct conversion

Previous experiments with larger language models have demonstrated the importance of balancing reasoning capability with practical CPU inference performance.

Thinking-based processing will only be considered for product integration when its benefits justify the additional computational requirements.

## Research 03 — Multimodal & Image-to-Prompt

Investigate multimodal prompt authoring and image-based input processing.

### Research Objectives

- Evaluate local multimodal language models
- Investigate CPU-based visual encoding
- Interpret visual composition, subjects, lighting, and environmental characteristics
- Convert visual information into structured prompts
- Investigate Image-to-Prompt workflows
- Combine image references with natural language instructions
- Evaluate compatibility with model-specific profiles
- Measure memory requirements and processing performance

The objective is not to develop an image generation engine.

It is to expand the ways in which users can communicate creative intentions to existing generative AI models.

## Research 04 — Alternative Language Model Architectures

Expand research beyond the current Qwen-based reference architecture.

### Research Objectives

- Evaluate Mistral and other suitable local language models
- Investigate architecture-specific prompt templates
- Evaluate tokenization and output termination behavior
- Improve structured output compatibility
- Evaluate multilingual performance
- Compare prompt conversion accuracy
- Investigate reusable model adapter interfaces

Alternative architectures will be evaluated independently rather than adopted solely because of their general-purpose benchmark performance.

## Research 05 — Next-Generation CPU Inference

Maintain BABEL's CPU-first philosophy while exploring more advanced capabilities.

### Research Objectives

- Evaluate emerging CPU inference optimizations
- Investigate efficient quantization strategies
- Improve memory efficiency
- Reduce unnecessary token generation
- Evaluate architecture-specific performance characteristics
- Investigate practical multimodal inference requirements
- Maintain coexistence with GPU-intensive generation workflows

Advanced functionality should not unnecessarily compromise the hardware accessibility that defines BABEL.

---

# Research-to-Product Integration

Experimental technologies must pass practical validation before being considered for integration into the primary application.

```text
Technology Identification
          |
          v
Feasibility Evaluation
          |
          v
Isolated Research
          |
          v
Prototype Development
          |
          v
Performance & Accuracy Evaluation
          |
          v
Practical Workflow Validation
          |
          v
Compatibility & Regression Evaluation
          |
          v
Product Integration Decision
```

Research outcomes that do not meet practical requirements may be documented, deferred, or reconsidered when improved technologies become available.

Successful research does not automatically guarantee immediate product integration.

---

# Development Principles

All development and research activities are guided by the following principles.

| Principle | Objective |
| :--- | :--- |
| **Language Accessibility** | Reduce language-related barriers to generative AI |
| **User Intent Preservation** | Respect the user's original creative intentions |
| **Local First** | Maintain independence from external inference services |
| **CPU First** | Preserve GPU resources for primary generation workflows |
| **Purpose-Built Architecture** | Prioritize specialized prompt authoring capabilities |
| **Modular Development** | Enable sustainable maintenance and expansion |
| **Validation First** | Evaluate technologies through practical testing |
| **User Experience** | Keep advanced technology accessible and usable |
| **Sustainable Development** | Balance innovation with product reliability |

---

# Community-Driven Development

BABEL's roadmap will continue to evolve through practical usage, technical research, and community participation.

Community contributions may influence:

- Language support priorities
- Generative AI model compatibility
- Feature development
- Hardware compatibility
- Documentation and localization
- Bug fixes and usability improvements
- Research priorities

Development priorities may change as the generative AI ecosystem evolves.

The roadmap is a living document and will be updated throughout the project's development.

---

<div align="center">

**Think Simply. Easy Write. Easy Copy.**  
**Beyond the Limits of Prompt Engineering.**

*Team BABEL*

</div>