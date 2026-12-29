# BABEL Prompt Maker — Development History

[한국어](HISTORY.md) | English

> BABEL Prompt Maker was developed and validated through limited distribution, then moved to public open-source development on GitHub starting with 2.2.1.
> This document records the development process before the public release, in stage order. It includes failures, discarded approaches, and deferred acceptance, not only successful stages.
>
> Dates are given only for milestones confirmed by execution logs and GitHub records. The conversation records carry no per-message timestamps, so the remaining stages are described in version order only. Nothing unverified is stated as established fact.

## Confirmed Milestones

| Date | Event | Source |
|---|---|---|
| 2026-11-26 | RC 0.6 development instructions begin (base version RC 0.5) | Codex execution log |
| 2026-11-30 | RC 0.8.0 final QA, RC 0.8.2 package built | Codex execution log |
| 2026-12-01 | Transition to 1.0.0 maintenance, development environment cleanup | Codex execution log |
| 2026-12-10 | From 1.1.2 Phase 1 multi-engine research to 1.3.0 integration | Codex execution log |
| 2026-12-14 | 2.0.0 Phase 7 packaging and installation validation passed | Codex execution log |
| 2026-12-16 | GitHub repository created | GitHub |
| 2026-12-24 | v2.2.1 public release | GitHub |

## Stage Summary

| Stage | Focus |
|---|---|
| Phase 0–1 | Problem definition, independent per-model profiles |
| Phase 2–2.2 | Model size, quantization, and specialist-model comparison; execution vs. meaning preservation |
| Phase 2.3–2.5 | Separating instruction and parser effects; explicit timing preserved in code |
| R1–R7 · Regenerator | Refactoring, human review structure, GUI redesign |
| Beta 1–2 | Real-use flow, readability, stabilization |
| RC 0.2–0.8 | Dynamic output budget, audio restructuring, GUI QA |
| 1.0.0 | Release packaging, maintenance transition |
| 1.1.x | Trigger library, library regression and deferred acceptance |
| 1.2.0 | Model adapters; official support separated from permission to run |
| 1.3.0 | N2P and P2P integration, cross-media conversion blocked |
| Thinking research | Frozen after failing acceptance criteria |
| 2.0.0 | Engine stabilization, CPU optimization, long-form handling |
| 2.1.0 | WAN and LTX profiles, new CI |
| 2.2.0 | Library system overhaul, external prompt library |
| 2.2.1 | Stabilization, move to public GitHub distribution |

## Development Stages

### Planning and Phase 0–1
The problem was defined as converting Korean natural language into model-specific English prompts. Prompt research and independent per-model rule data were designed, starting with a small model and scaling up only if quality fell short. Each generator and version received a fully independent profile, with shared parts limited to server communication, I/O, and file management.

### Phase 2: Model and Engine Validation
Execution success and meaning preservation were evaluated separately. Structural pass rates and semantic accuracy were not merged into a single metric, and the scope of isolation observations and error tests was recorded separately.

### Phase 2.1: Scaling Model Size
The model was scaled from 1.7B to 4B, comparing Q4 and Q8 under identical inputs and conditions. The 4B Q8 scored highest on strict passes, but unreviewed automatic use was rejected; it was selected only as a candidate for further research.

### Phase 2.2: Specialist Model Candidates
Specialist candidates such as Mi:dm and a dedicated Prompt Enhancer were compared. Evidence showed that changing size and quantization alone would not solve the meaning-preservation problem, so Qwen3 4B Q8 was kept as the provisional research target while instructions and the parser were experimented on separately.

### Phase 2.3–2.5: Instructions and Structuring
Parser improvements and instruction improvements were compared in isolation. A low-cost single change was discarded based on its failure, and explicitly stated times and ordering were moved to code preservation instead of model generation. This stage confirmed that structural validity does not guarantee meaning preservation.

### Refactoring R1–R7 and Regenerator
R1–R3 verified reliability before integration, and R5–R7 built human meaning review and state preservation into the structure. R4 was an intentionally skipped number. Regenerator 1–2 then handled GUI integration and redesign.

### Beta 1 and Beta 2
Beta patches covered resuming unfinished work, text-writing flow, readability, and stabilization. Real-use model comparisons separated model quality problems from profile problems. After a case where a usage conservation limit caused work to stop early, the principle was set that saving does not replace completion criteria or validation scope.

### Profile Paths and RC
A problem was found where edits to the shared profile were shadowed by the user copy, and the path scheme was reorganized. Internal validation packages and external-feedback RCs were kept distinct.

### RC 0.2 Hotfix and 0.3–0.4 Restructuring
A fixed output limit was found to break on complex scenes, so the actual tokenizer began counting input tokens and allocating the output budget dynamically. This lineage continues into the 2.0 long-form handling; the dynamic budget itself was not first introduced in 2.0.

### RC 0.3–0.5 Audio Restructuring
Preservation of original dialogue was separated from translation of audio descriptions. The first prototype was held back for not meeting its progression criteria; after resuming, the structure where code assembles the original dialogue was applied to the product.

### RC 0.6–0.8 GUI and QA
GUI improvements, user settings, benchmarks, and presets were covered. QA reproduced a defect where explanatory preambles remained in the output, and product defects were distinguished from outdated test expectations. Automated test passes, real inference validation, and release approval were recorded as separate judgments.

### Release 1.0 and Maintenance
The boundaries of 1.0.0 packaging and validation were recorded and the maintenance regime was organized. Old development and result folders were cleaned up while reports and source records were preserved.

### 1.1.0 Package Design and Path Revision
The full installer and the update package were separated into distinct deliverables, and the requirements and paths for a custom-UI installer were revised.

### Library and 1.1.x
The trigger library and the Qwen-Image profile went from design to implementation, and the library was improved through 1.1.1–1.1.2.

### 1.1.1-B Library Regression and Deferred Acceptance
The issue was reproduced from feedback, its cause identified, and a fix made, but screen-verification evidence did not meet the requirements, so full acceptance was deferred. The public version was 1.1.2; 1.1.1-B was an internal identifier.

### Model Adapters and 1.2
After multi-model research, 1.2.0 supported validated models and profiles, and 1.2.0-A separated official support from permission to run so unsupported combinations could still run after a warning. Executability does not mean validation is complete.

### N2P, P2P, and 1.3
After baseline measurement and common-engine separation, P2P — converting an existing prompt into another profile's expression — was integrated. Cross-media conversion between image and video was blocked before the LLM call because of information loss. When requirements changed, past experiments were kept as a change to the support contract rather than deleted.

### Thinking Research and Freeze
Restricted selection, native reasoning, JSON Schema, and deterministic assembly were tested, but new independent cases failed the expansion-score and constraint-preservation criteria, so the work was frozen. Conflicting constraints were introduced even when the output was structurally valid.

### 2.0 Engine Stabilization and Packaging
CPU optimization and parallel load, long-form P2P, GUI acceptance, and packaging were validated. A shared prompt cache reduced follow-up request time, and the long-form output budget was combined with repetition and incomplete-output checks. Automated test passes, meaning preservation, technical approval, and release approval were recorded separately.

### 2.0.1–2.0.2
2.0.1 covered the CPU resource allocation slider, and 2.0.2 was an art and GUI update rather than an engine update.

### 2.1.0 Video Model Support Expansion
WAN and LTX profiles were added and integrated into N2P and P2P. New CI and icons were applied, and the resource monitor position was fixed.

### 2.1.1–2.1.3 Library Management Improvements
2.1.1 covered bug fixes and staff credits, 2.1.2 prompt library management improvements, and 2.1.3 library sorting and UI improvements.

### 2.2.0 Library System Overhaul
An external prompt library was added, and the trigger library was converted to a main-screen embedded UI. A dedicated trigger load popup was separated out, supporting multi-set combinations and placement positions, with trigger text inserted verbatim without translation or rewriting. A library content-hiding feature was also added.

### 2.2.1 Stabilization
UI problems in the new 2.2.0 features and trigger-load linkage errors were fixed. The load popup's temporary selection state was separated from the generation screen's actual applied state.

### 2.2.1-A
A problem was reported where settings labels rendered incorrectly at UI scaling of 110% or below in one tester's environment. It did not reproduce in the development environment, so the direction was set to compare that label's implementation against the previous version first, without touching global font settings.

### Move to Public Distribution — 2.2.1
Distribution moved from limited release to public open-source development on GitHub.

## Recording Principles

- Implementation errors, feedback-driven improvements, model meaning limits, and validation gaps are distinguished.
- Test counts are not summed as evidence of real-use quality. Test type and scope are recorded together.
- Advice, technical approval, release approval, and actual release are recorded as separate events.
- When requirements change, past experiments are kept as a change to the support contract rather than deleted.
- Feature approval and task completion are separated. An approval condition for one change is not mistaken for a stop condition for the whole task.

## Basis and Limits of This Document

- Stage descriptions were reconstructed from development conversation records, development chronology notes, ADRs, and failure-case records.
- Up to 2.0.0, Codex execution logs back the implementation process. From 2.1.0 onward, the account is based on instructions and reports in the conversation records and is not an independent verification of completed implementation.
- Dated milestones are limited to those confirmed by execution logs and GitHub records.
