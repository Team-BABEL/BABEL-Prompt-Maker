[한국어](CONTRIBUTING.md) · [README](README.en.md)

<div align="center">

# Contributing to BABEL

**Beyond the Limits of Prompt Engineering.**

*Team BABEL*

[한국어](CONTRIBUTING.md) · [README](README.en.md) · [Development Philosophy](PHILOSOPHY.en.md) · [Roadmap](ROADMAP.en.md)

</div>

---

## Welcome

Thank you for your interest in contributing to BABEL Prompt Maker.

BABEL is an independent open-source project dedicated to improving accessibility and usability within the generative AI ecosystem.

We welcome contributions from developers, creators, translators, testers, researchers, and everyday users.

Programming experience is not required to contribute. Practical feedback and real-world usage experiences are equally valuable to the project's development.

## 1. Ways to Contribute

| Contribution | Description |
| :--- | :--- |
| Bug Reports | Identify application errors and unexpected behavior |
| Feature Suggestions | Propose new features and usability improvements |
| Compatibility Reports | Share hardware, operating system, and language model compatibility results |
| Model Profiles | Improve or introduce generative AI model profiles |
| Language Support | Improve multilingual prompt processing and localization |
| Documentation | Improve guides, explanations, and technical documentation |
| Testing | Validate existing features, updates, and experimental functionality |
| Code Contributions | Improve application functionality, reliability, and performance |
| Research | Explore technologies relevant to BABEL and BABEL Next GEN |

Every meaningful contribution helps improve BABEL.

## 2. Reporting Bugs

Please use [GitHub Issues](https://github.com/Team-BABEL/BABEL-Prompt-Maker/issues) to report bugs.

Use [Discussions](https://github.com/Team-BABEL/BABEL-Prompt-Maker/discussions) for installation and usage questions. Use the [issue forms](https://github.com/Team-BABEL/BABEL-Prompt-Maker/issues/new/choose) for bugs, concrete feature requests, and language model or hardware compatibility reports. Do not post security vulnerabilities or personal information in public issues; remove personal paths, usernames, API keys, and other sensitive details from logs and screenshots. Community reports are separate from official compatibility certification.


Before submitting a report, check whether a similar issue has already been reported.

A useful bug report should include:

- BABEL version
- Windows version
- Steps to reproduce the issue
- Expected behavior
- Actual behavior
- Relevant screenshots or error messages, if available

For inference-related issues, additional information may include:

- CPU model
- Available system memory
- Language model name
- GGUF quantization format
- Selected generation profile
- Relevant inference settings

Please remove personal information, private prompts, credentials, and other sensitive data before submitting logs or screenshots.

### Bug Report Example

```text
BABEL Version:
Windows Version:

CPU:
RAM:
Language Model:
Quantization:
Generation Profile:

Issue Description:

Steps to Reproduce:
1.
2.
3.

Expected Behavior:

Actual Behavior:

Additional Information:
```

Not every field is required. Provide information relevant to the reported issue.

## 3. Feature Suggestions

BABEL welcomes suggestions that improve accessibility, usability, compatibility, and practical prompt authoring workflows.

When proposing a feature, consider describing:

- The problem you are experiencing
- The proposed feature or improvement
- How it would benefit users
- Relevant use cases
- Potential limitations or implementation considerations

Technical implementation knowledge is not required.

Feature suggestions will be evaluated according to their practical value, technical feasibility, maintenance requirements, and consistency with BABEL's development philosophy.

Submitting a suggestion does not guarantee its implementation.

## 4. Hardware and Compatibility Reports

BABEL is designed to operate across different Windows-based computing environments.

Community compatibility reports help identify issues that may not appear within Team BABEL's existing testing environments.

Useful reports may include:

- AMD and Intel CPU compatibility
- Different system memory configurations
- Windows version compatibility
- Display resolution and DPI scaling
- Language model compatibility
- Inference performance
- Installation and update behavior

Successful compatibility reports are also welcome.

Knowing that BABEL operates correctly in a particular environment is valuable even when no issue is encountered.

## 5. Generative AI Model Profiles

BABEL uses dedicated profiles to adapt prompts to different generative AI models.

Contributors may propose:

- New image generation model profiles
- New video generation model profiles
- New audio generation model profiles
- Improvements to existing prompt conversion rules
- Model-specific prompt structures
- Corrections to outdated model behavior
- Compatibility improvements for updated model versions

Where possible, profile contributions should include:

- Target model name and version
- Relevant official documentation or technical references
- Example input and output prompts
- Practical testing results
- Known limitations

Profile development should prioritize accurate intent preservation and meaningful compatibility rather than unnecessary prompt expansion.

## 6. Language Support and Localization

Language accessibility is a fundamental part of BABEL's mission.

Contributors can help expand BABEL's accessibility through:

- Multilingual prompt conversion testing
- Language-specific evaluation examples
- Identification of translation and interpretation errors
- User interface localization
- Documentation translation
- Improvements to language-specific expressions

Native speakers and users familiar with local linguistic conventions are particularly valuable to this effort.

Language contributions should preserve the meaning and intent of the original content rather than rely exclusively on literal translation.

## 7. Documentation Contributions

Clear documentation is essential to making BABEL accessible.

Documentation contributions may include:

- Installation guides
- User guides
- Troubleshooting documentation
- Language model configuration guides
- Generation profile documentation
- Technical documentation
- Frequently asked questions
- Translations

Documentation should remain accurate, understandable, and accessible to users with different levels of technical experience.

Experimental or planned features should be clearly distinguished from currently available functionality.

## 8. Code Contributions

Code contributions are welcome.

For substantial architectural changes or major new features, opening a GitHub Issue before implementation is encouraged.

### General Workflow

1. Fork the repository.
2. Create a dedicated development branch.
3. Implement the proposed changes.
4. Test the affected functionality.
5. Document relevant changes.
6. Submit a pull request.

### Development Guidelines

Contributions should:

- Preserve existing functionality wherever possible.
- Follow the existing project architecture and coding conventions.
- Avoid unnecessary dependencies.
- Maintain compatibility with local CPU-based inference.
- Respect the separation between inference, prompt processing, profiles, and the user interface.
- Include relevant documentation or testing information.
- Avoid unrelated changes within the same pull request.

Large changes may be divided into smaller, independently reviewable contributions.

### AI-Assisted Development

AI-assisted development tools are welcome.

Contributors remain responsible for understanding, reviewing, and testing submitted changes.

AI-generated contributions must meet the same quality, licensing, and compatibility requirements as other contributions.

## 9. Pull Requests

A pull request should clearly describe:

- The purpose of the change
- The issue or limitation being addressed
- The affected functionality
- Relevant implementation decisions
- Testing performed
- Known limitations, if any

### Pull Request Example

```text
Summary:

Related Issue:

Changes:

Testing Performed:

Compatibility Considerations:

Known Limitations:
```

Team BABEL may request revisions, additional testing, or clarification before accepting a contribution.

Contributions may be accepted, revised, deferred, or declined according to the project's technical requirements and development direction.

## 10. BABEL Next GEN Contributions

BABEL Next GEN explores experimental and next-generation prompt authoring technologies.

Research contributions may include:

- Local language model evaluation
- Thinking-based prompt processing
- Multimodal inference
- Image-to-Prompt research
- Alternative language model architectures
- CPU inference optimization
- Benchmarking and evaluation methodologies

Experimental contributions should clearly identify their research status, technical requirements, and known limitations.

Research results should not be presented as production-ready functionality without appropriate validation.

Unsuccessful experiments and documented technical limitations are also valuable research contributions.

## 11. Development Principles

Contributions should remain consistent with BABEL's fundamental development principles.

| Principle | Objective |
| :--- | :--- |
| **User Intent Preservation** | Respect the user's original creative intentions |
| **Language Accessibility** | Reduce language-related barriers |
| **Local First** | Preserve local processing independence |
| **CPU First** | Preserve GPU resources for generation workflows |
| **Purpose-Built Architecture** | Focus on prompt authoring |
| **Accessibility Before Complexity** | Maintain a practical and understandable user experience |
| **Sustainable Development** | Balance innovation with maintainability |

BABEL is designed to assist users, not to replace their creative judgment.

For additional information, see [Development Philosophy](PHILOSOPHY.en.md) and [Development Roadmap](ROADMAP.en.md).

## 12. Licensing and Intellectual Property

BABEL's source code is distributed under the GNU General Public License v3.0.

By submitting a contribution intended for inclusion in BABEL's source code, contributors agree that their contribution may be distributed under the project's applicable source code license.

Contributors should only submit material they have the right to contribute.

Third-party code, documentation, assets, and other resources must comply with their respective licenses and attribution requirements.

External AI models and model weights remain subject to their respective licenses.

Team BABEL branding, BABEL product logos and icons, and Velia theme assets are governed by a separate brand protection policy.

Please refer to the repository's license files and third-party notices for further information.

## 13. Security and Privacy

Please do not publicly disclose:

- Personal or sensitive user information
- Credentials, API keys, or access tokens
- Private prompts or user-generated content without permission
- Sensitive security vulnerability details before responsible disclosure

Potential security vulnerabilities should be reported privately to Team BABEL through the project's designated contact channel.

## 14. Community Conduct

BABEL aims to maintain a constructive and welcoming development environment.

Participants are expected to:

- Treat other community members respectfully.
- Provide constructive feedback.
- Respect different levels of technical experience.
- Focus discussions on relevant project topics.
- Avoid harassment, personal attacks, and discriminatory behavior.
- Respect the privacy and intellectual property of others.

Technical disagreements are a natural part of development. They should be addressed through constructive discussion and practical evidence.

## 15. Contribution Recognition

Team BABEL values both technical and non-technical contributions.

Development, testing, documentation, localization, research, design, and practical feedback all contribute to the project's progress.

Contributors may be acknowledged through repository contribution records, release notes, project documentation, or other appropriate project credits.

---

<div align="center">

**Every meaningful contribution matters.**

**Think Simply. Easy Write. Easy Copy.**

**Beyond the Limits of Prompt Engineering.**

*Team BABEL*

</div>