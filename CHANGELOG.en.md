[한국어](CHANGELOG.md) · [README](README.en.md)

<div align="center">

# BABEL — Changelog

**Beyond the Limits of Prompt Engineering.**

*Team BABEL*

[한국어](CHANGELOG.md) · [README](README.en.md) · [Roadmap](ROADMAP.en.md)

</div>

---

## Overview

This document records notable changes throughout
the development history of BABEL, including
versions developed before its public open-source release.

## [Unreleased]

## [2.2.1]

**Release Type:** Initial Public Open-Source Release

### Changed

- Relicensed the project under **GNU General Public License v3.0 (GPL-3.0)** for the initial public open-source release.

### Improved

- Finalized repository structure and release documentation for the initial public open-source release on GitHub.

### Fixed

- Fixed UI layout overlapping issues.
- Fixed Vault loading status display inconsistencies.
- Fixed updater UI rendering breakage.
- Fixed Trigger Vault category filtering behavior.

---

## [2.2.0]

**Release Type:** Release

### Added

- External prompt vault support for managing reusable prompt assets outside the default storage.
- Trigger import popup with configurable insertion placement.

---

## [2.1.1]

**Release Type:** Release

### Added

- Official staff roll and credits screen.
- Favorites, sorting, and resizable column widths in the Prompt Vault and Trigger Vault.

---

## [2.1.0]

**Release Type:** Release

### Added

- Research and profile integration for WAN Video and LTX Video generation models.
- New CI asset set (6 variants) and updated application icon (`BABEL.ico`).

### Changed

- Revised font licensing disclosures (Pretendard and JetBrains Mono) and proprietary asset rights statements.

---

## [2.0.2]

**Release Type:** Internal Test

### Added

- Easter egg triggered by clicking the Babel Tower icon 10 times.
- Velia dedicated Light/Dark themes with status-responsive character expressions and SF line design elements.

### Changed

- Reset temporary prompts automatically when restarting the application.
- Reorganized patch note files into a dedicated `PATCH_NOTES` directory.

---

## [2.0.1]

**Release Type:** Release

### Added

- CPU inference thread allocation slider (10%–100%, in 5% increments) with automatic logical processor detection.

---

## [2.0.0]

**Release Type:** Release

### Added

- Official support for P2P (Prompt to Prompt) conversion.
- Variable CPU thread allocation and shared prompt caching.

### Changed

- Separated experimental Thinking (Detail Up) feature into research freeze status.

### Improved

- Reduced inference time by 55.2%–60.8% (measured under internal local CPU benchmark conditions) through Prefill optimization and shared prompt caching.

---

## [1.2.0]

**Release Type:** Release

### Added

- Multi-architecture GGUF metadata adapter supporting Qwen, Gemma, and Mistral families.
- Policy allowing execution of unoptimized models after displaying a warning prompt.

### Improved

- Restored full text drag-and-selection usability across output views.
- Validated quality benchmarks confirming support for Qwen3.5 4B (93.70 score) and Gemma E4B image/editing modes (100 score), while placing Mistral and Gemma H3 modes on hold.

---

## [1.1.2]

**Release Type:** Release

### Changed

- Unified shared vault styling via `vault_style.py` across both Prompt Vault and Trigger Vault.
- Standardized model color badges and checkbox styling.
- Relocated title editing controls and unified timestamp formatting to `YY/DD/MM HH:MM`.

### Added

- Three dedicated copy button options for vault entries.

### Fixed

- Fixed selection highlight color mismatch and duplicate badge rendering bugs.

---

## [1.1.1]

**Release Type:** Release

### Added

- Trigger Vault table view with 14 primary categories and model-based classification.
- Qwen-Image mode toggle buttons.
- 4-panel split layout (Draft C) for the Prompt Vault.

### Fixed

- Fixed hardcoded default model path error on fresh installations.
- Fixed benchmark screen clipping issues.
- Fixed `E1007` error blocking prompt generation in `OFFLINE` mode.

---

## [1.1.0]

**Release Type:** Release

### Added

- Qwen-Image profile supporting standard generation and image editing modes.
- Official Trigger Vault menu promoted into primary navigation.
- Rounded UI updater based on the RC 0.8.4 `Installer.cs` architecture.

### Removed

- Removed redundant side panel hamburger toggle button.

---

## [1.0.0]

**Release Type:** Release

### Added

- Official A4 9-page Quick Start Guide (`BABEL_Prompt_Maker_1.0.0_Quick_Start_Guide_KO.pdf`) and editable HTML source.
- Self-extracting main installer (`BABEL_Setup`), differential updater (`BABEL_Update`), and integrated release notes PDF viewer.

---

## [RC 0.8.4]

**Release Type:** RC

### Added

- Generation cancel control and configurable completion banner duration.
- Multi-select actions, entry type badges, and top navigation bar in the Prompt Vault.
- Self-extracting installer (`BABEL_Setup`) and differential updater (`BABEL_Update`).

### Changed

- Standardized UI terminology across the application.

---

## [RC 0.8.2]

**Release Type:** RC

### Added

- Offline differential updater proof-of-concept (`BABEL_Update_RC082`).

### Changed

- Finalized copy across all 5 license disclosure tabs.

---

## [RC 0.8.1]

**Release Type:** RC

### Added

- Multi-select checkbox support for negative presets.

---

## [RC 0.8.0]

**Release Type:** RC

### Added

- Preset system featuring 7 Positive and 8 Negative presets derived from 30 photorealistic reference items.

### Removed

- Removed the circular resource monitor widget.

### Fixed

- Resolved final QA items (01–09) and `response_cleanup.py` issues, achieving 121/121 passing automated tests.

---

## [RC 0.7]

**Release Type:** RC

### Added

- Single-model and multi-model (up to 3 sequential models) benchmark interface inside Settings.
- Session-scoped temporary benchmark preservation and simultaneous JSON + Markdown export.

---

## [RC 0.6.2]

**Release Type:** RC

### Improved

- Stabilized local inference server lifecycle management and exception recovery.
- Added pre-flight available RAM checks and improved path compatibility.

### Changed

- Updated license notices and replaced corporate identity (CI) assets.

---

## [RC 0.6]

**Release Type:** RC

### Added

- Dedicated Image and Video workspace menus with a left-right split layout and model selector dropdown.
- Light/Dark theme modes and optional gradient toggle.
- Unified `ONLINE` / `OFFLINE` status toggle button.
- Three resource monitor styles (Circular, Box, Graph) unified at 51px height with 4 color themes and configurable refresh intervals (1–5s).

### Improved

- Accelerated theme switching performance by 85.8%.

---

## [RC 0.5]

**Release Type:** RC

### Changed

- Redesigned audio pipeline to separate raw dialogue text from voice direction descriptions.
- Enforced Python-side dialogue preservation with multi-speaker and range-based instructions.

### Improved

- Reduced integrated H3 generation time by 14.6% and audio token usage by 46.7%.

### Fixed

- Blocked accidental mouse wheel value changes on numeric and selector inputs.

---

## [RC 0.4]

**Release Type:** RC

### Changed

- Updated custom license documentation.

### Improved

- Improved FLUX constraint preservation accuracy and added cross-verification against the actively running model.

---

## [RC 0.3]

**Release Type:** RC

### Added

- Real-time CPU and RAM usage monitoring widgets.

---

## [RC 0.2 Hotfix 1]

**Release Type:** RC

### Added

- Millisecond-precision logging, unique request IDs, and first differential patch distribution (1.57 MiB, 97.3% size reduction).

### Fixed

- Resolved long-input output truncation (`ValidationError`) via dynamic token budgeting (256–1,024 tokens) and dynamic request timeouts.

---

## [0.1 RC]

**Release Type:** RC

### Added

- Official product naming **BABEL Prompt Maker (BPM)** with `Babel-Tower.ico` icon and in-app license viewer UI.
- `babel_paths.py` path abstraction for standalone portable packaging.
- LoRA trigger keyword conversion support.

---

## [Beta 2]

**Release Type:** Beta

### Added

- Integrated 5 H3 generation modes (T2VA, I2VA, FL2VA, L2VA, Reference).
- Background and camera presets, multi-subject inputs, and per-item audio toggles.
- 5 UI themes, Pretendard and JetBrains Mono typography, Lucide icons, 6 UI scale presets, and session-scoped temporary logs.

### Improved

- Enhanced notification visibility and optimized prompt rules for Pony, SDXL, and FLUX.

### Fixed

- Fixed reference image validation errors.

---

## [Beta 1]

**Release Type:** Beta

### Added

- Windows PySide6 GUI with dark purple theme and connected sidebar navigation.
- Prompt Vault storage feature.
- `TimelineReviewService` unified API and JSON session save/restore system.
- Python-based timeline structuring and H3 parser improvements.
- Initial local CPU engine built on `llama.cpp` with 15 isolated model profiles across 76 files.

### Changed

- Pinned runtime environment to Python 3.10 and suppressed background CMD console windows.
- Selected `Qwen3-4B-Q8_0` as the provisional baseline model after comparing 7 lightweight local models.

### Removed

- Removed redundant model info panel, example library, and duplicate settings buttons.

---

<div align="center">

**Think Simply. Easy Write. Easy Copy.**

**Beyond the Limits of Prompt Engineering.**

*Team BABEL*

</div>