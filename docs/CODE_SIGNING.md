# Code signing policy

**Release files are not signed yet**, so Windows SmartScreen may show an "unknown publisher" warning. The project plans to apply to [SignPath Foundation](https://signpath.org/), which signs open-source programs for free. This page describes how signing will work if the project is accepted:

> Free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

## Team roles

- **Committers and reviewers:** [`@tibrusjer`](https://github.com/tibrusjer)
- **Approvers:** [`@tibrusjer`](https://github.com/tibrusjer)

All accounts with write access to this repository or access to SignPath must use multi-factor authentication. Contributions from outside the project are reviewed in pull requests before being merged, and every release signing request will be approved manually.

## Build and signing process

Signed releases will be built exclusively on GitHub-hosted runners directly from the public source code in [`tibrusjer/cs2-chat-translator`](https://github.com/tibrusjer/cs2-chat-translator) through [`.github/workflows/build.yml`](../.github/workflows/build.yml):

1. The OBS Studio plugin (`obs-plugin/cs2-chat-translator.dll`) is compiled from [`obs-plugin/plugin.c`](../obs-plugin/plugin.c).
2. The CTranslate2 inference extension (`ctranslate2`) is compiled from the public [`OpenNMT/CTranslate2`](https://github.com/OpenNMT/CTranslate2) and [`oneapi-src/oneDNN`](https://github.com/oneapi-src/oneDNN) sources without proprietary Intel MKL or Intel OpenMP binaries.
3. PyInstaller packs Python, the open-source libraries and the app into `CS2 Chat Translator.exe` and its `_internal` folder, Inno Setup builds `CS2-Chat-Translator-Setup-<version>.exe`, and `installer/portable.py` creates `CS2-Chat-Translator-Portable-<version>.zip`.
4. Build artefacts uploaded by the GitHub Actions workflow will be submitted to SignPath.io with origin verification enabled, so only binaries produced by the public workflow can be signed.

## Licences of distributed files

All code and libraries packaged inside the installer and the portable archive are covered by OSI-approved open-source licences (MIT, Apache-2.0, BSD-3-Clause, and the Python Software Foundation Licence), with their full texts included in the `licenses` folder of every build.

The translation model ([NLLB-200](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8), licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) for non-commercial use) is **not** part of the signed packages or repository; it is downloaded separately onto the user's PC and verified by SHA-256 checksum.

## Privacy policy

See the [Privacy policy](PRIVACY.md) for full details on local data storage and every network request the program can make.
