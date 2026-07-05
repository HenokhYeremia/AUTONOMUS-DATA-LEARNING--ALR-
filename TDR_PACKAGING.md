# TDR: Packaging and Distribution Strategy for Autonomous Learning Runtime (ALR)

| Field | Value |
|---|---|
| **TDR ID** | TDR-001-PACKAGING |
| **Status** | Proposed |
| **Date** | 2026-07-05 |
| **Author** | Architecture Team |
| **Approver** | TBD |
| **Supersedes** | N/A |
| **Superseded By** | N/A |

---

## 1. Context

The Autonomous Learning Runtime (ALR) is a desktop application that brings production-grade machine learning capabilities to end users in a fully offline, low-resource environment. ALR is architected as a three-tier system: a Tauri (Rust + TypeScript) front-end shell, a Python-based Knowledge Engine sidecar, and a local storage layer that manages user datasets, models, and configuration. The application targets non-technical users who need to run machine learning workflows without internet access, without administrative privileges for package management, and without any prior Python or ML expertise.

The packaging and distribution strategy is a foundational architectural decision because it constrains the user experience from first touch: download size, install time, offline functionality, update experience, and platform coverage all flow from this decision. A poor packaging strategy would fragment the user base, increase support burden, and undermine the core value proposition of frictionless offline ML. This Technology Decision Record captures the evaluation, selection, and consequences of the chosen packaging approach.

The decision recorded here governs the v1.0 release and is expected to remain stable through at least the v2.x lifecycle absent a fundamental shift in distribution requirements such as mandatory app store listing or first-class mobile support.

---

## 2. Requirements

The packaging solution must satisfy the following requirements, derived from the ALR architecture principles and target user profile.

### 2.1 Functional Requirements

| ID | Requirement | Priority | Source |
|---|---|---|---|
| FR-01 | The application must install and run with zero network access after the initial download. | Critical | Offline-primary principle |
| FR-02 | The user must not be required to install Python, Node.js, Rust, or any runtime dependency. | Critical | Zero-friction UX |
| FR-03 | The initial download must be under 500 MB compressed, with a stretch target of 250 MB. | High | Low-resource user profile |
| FR-04 | The installed footprint must not exceed 1.5 GB on disk. | High | Low-resource user profile |
| FR-05 | Updates must be deliverable via direct download and applicable without internet access from the download point. | High | Offline-primary principle |
| FR-06 | The application must support Windows 10+, macOS 12+, and major Linux distributions (Ubuntu 20.04+, Fedora 36+, Debian 11+). | Critical | Cross-platform requirement |
| FR-07 | Code signing must be supported for Windows (Authenticode) and macOS (notarization) to avoid OS trust warnings. | Medium | Professional distribution |
| FR-08 | The Python Knowledge Engine must be bundled as a single file or shared library with no on-disk extraction of Python scripts visible to the user. | High | Zero-friction UX |
| FR-09 | The update mechanism must support delta updates (binary diffs) for patch releases to minimize download size. | Medium | Low-resource user profile |
| FR-10 | The installer must support silent/unattended installation for enterprise deployment scenarios. | Low | Future-proofing |

### 2.2 Non-Functional Requirements

| ID | Requirement | Priority | Source |
|---|---|---|---|
| NFR-01 | Install time must not exceed 120 seconds on a typical HDD. | High | User experience |
| NFR-02 | The packaging pipeline must be reproducible and buildable in CI without manual steps. | Critical | Engineering excellence |
| NFR-03 | The packaging toolchain must not introduce new language runtimes as build dependencies beyond Rust and Python, which are already in the toolchain. | High | Build simplicity |
| NFR-04 | Third-party auditability: end users and enterprise customers must be able to verify package checksums and, where desired, reproduce builds from source. | Medium | Trust and transparency |
| NFR-05 | The packaging solution must not preclude future distribution through app stores (macOS App Store, Microsoft Store, Snap Store). | Low | Strategic optionality |

---

## 3. Packaging Strategy

### 3.1 Platform-Specific Bundles

ALR uses the Tauri bundler as the primary packaging tool. The Tauri bundler is part of the Tauri v2 build toolchain and is invoked after the Rust front-end compilation and the TypeScript/JavaScript bundling (via Vite) complete. It produces platform-native installer formats with no additional tooling required.

**Windows — MSI Installer (primary), NSIS Installer (fallback).**

The MSI format provides enterprise-grade installation via Group Policy and silent install flags. It supports per-machine and per-user installation modes. The Tauri bundler generates the MSI using the Windows Template Studio WiX toolset, which is bundled with the Tauri CLI. For users who prefer a lighter installer, NSIS is available as an alternative. Both formats support code signing via Authenticode certificates loaded into the Windows certificate store. The installer includes the Tauri binary, the Python sidecar (see Section 3.2), and platform resources (icons, file association handlers, protocol handlers for `alr://` URIs).

**macOS — DMG Image.**

The DMG format is the convention for macOS application distribution outside the App Store. The Tauri bundler produces a `.dmg` file containing the `.app` bundle. The `.app` bundle is a standard macOS package directory containing the Rust binary, the Python sidecar, and framework resources. Code signing and notarization are handled by the Tauri bundler via `rcodesign` or the Apple `codesign` and `notarytool` utilities. Notarization is required for macOS Gatekeeper to allow the application to run without warning dialogs. The DMG includes a symbolic link to `/Applications` for one-step drag-and-drop installation.

**Linux — AppImage (primary), Debian `.deb` (secondary).**

AppImage is the recommended format for Linux distribution because it is distribution-agnostic, requires no root privileges to run, and bundles all dependencies in a single file. The Tauri bundler produces the AppImage using `appimagetool`. The AppImage contains the Rust binary, the Python sidecar, and all shared libraries that are not guaranteed to be present on target systems (notably GTK, WebKit, and OpenSSL). For users who prefer system package manager integration, the Tauri bundler can also produce a `.deb` package using `cargo-deb`. The `.deb` format declares dependencies on system-provided libraries, reducing bundle size but increasing platform coupling. The AppImage is the recommended format for v1 because it maximizes compatibility across the fragmented Linux desktop landscape.

### 3.2 Python Bundle — PyInstaller

The Python Knowledge Engine is the largest single component of the ALR distribution, accounting for approximately 60–70 percent of total bundle size. It includes the Python runtime, the Knowledge Engine application code, and third-party dependencies: scikit-learn, Polars, PyArrow, NumPy, SciPy, joblib, and a subset of the Hugging Face `transformers` library for offline model inference. Bundling this stack naively — for example, by shipping a full Python environment — would add hundreds of megabytes and introduce startup latency from package discovery.

PyInstaller is the selected bundling tool. PyInstaller analyzes the Python application, traces all module imports, collects the necessary shared libraries and Python bytecode, and produces a single directory (or optionally a single executable file via `--onefile`) that contains everything needed to run the application. The output is a standalone executable that does not depend on a system Python installation.

**Key decisions for the PyInstaller bundle:**

1. **One-file mode is rejected for the sidecar.** In `--onefile` mode, PyInstaller extracts the entire bundle to a temporary directory on every launch. For a 150–200 MB payload, this extraction introduces 3–8 seconds of startup latency on HDDs and doubles the temporary storage requirement. Instead, the sidecar is packaged as a `--onedir` bundle — a directory with the executable entry point and all dependencies in adjacent directories. The Tauri bundler includes this directory as a resource and copies it to the application data directory on first launch. Subsequent launches run directly from the extracted location.

2. **Binary stripping and UPX compression.** PyInstaller supports UPX compression of bundled shared libraries. For ALR, UPX compression reduces the PyInstaller output size by approximately 40 percent (from ~280 MB to ~170 MB for the full dependency set). The trade-off is a modest increase in startup time (200–500 ms) for decompression. This is acceptable given the cold-start nature of the sidecar.

3. **Excluded modules.** The PyInstaller spec file explicitly excludes modules that are not required by the Knowledge Engine: `tkinter`, `test`, `distutils`, `setuptools`, `pip`, `idlelib`, `turtle`, `multiprocessing` (partially retained for joblib), and all GUI backends. Manual dependency tracing combined with `--exclude-module` reduces the bundle size by approximately 30 MB.

4. **Hidden imports.** PyInstaller's static analysis misses some dynamic imports, particularly in scikit-learn's submodule architecture and in `polars`'s Rust extension. These are declared as `hiddenimports` in the spec file after manual testing. The spec file is maintained under version control and validated in CI.

5. **Platform-specific builds.** PyInstaller must be run on the target platform because it bundles platform-specific shared libraries and the Python interpreter itself. The CI pipeline produces three PyInstaller bundles per release (Windows, macOS, Linux) and attaches them to the release artifact. Cross-compilation is not attempted due to CPython's platform-specific build artifacts.

**Expected size of the PyInstaller bundle:**

| Component | Estimated Size |
|---|---|
| Python 3.11 runtime (minimal) | 12 MB |
| Knowledge Engine code | 4 MB |
| NumPy + SciPy | 45 MB |
| scikit-learn | 55 MB |
| Polars + PyArrow | 35 MB |
| joblib + cloudpickle | 8 MB |
| Hugging Face tokenizers + transformers subset | 30 MB |
| UPX compression savings | −70 MB |
| **Total (compressed)** | **~119 MB** |
| **Total (uncompressed on disk)** | **~200 MB** |

### 3.3 Distribution Channels

**Primary channel: GitHub Releases.**

GitHub Releases serves as the canonical distribution point for ALR. Each release publishes the following assets:

- `ALR-x.y.z-windows-x64.msi` (Windows MSI installer)
- `ALR-x.y.z-windows-x64.exe` (Windows NSIS installer, optional)
- `ALR-x.y.z-macos-x64.dmg` (macOS DMG for Intel)
- `ALR-x.y.z-macos-aarch64.dmg` (macOS DMG for Apple Silicon)
- `ALR-x.y.z-linux-x86_64.AppImage` (Linux AppImage)
- `ALR-x.y.z-linux-x86_64.deb` (Linux Debian package, optional)
- `checksums-sha256.txt` (SHA-256 checksums for all assets)
- `RELEASE_NOTES.md` (release notes in markdown)
- `source-code.tar.gz` and `source-code.zip` (source archives)

GitHub Releases provides the following capabilities used by ALR:

- **Release notes with markdown rendering.** Each release documents new features, bug fixes, known issues, and upgrade instructions.
- **Asset checksums.** SHA-256 checksums are generated by the CI pipeline and published alongside assets. Users and enterprise customers verify downloads before installation.
- **API access.** The GitHub Releases API enables the Tauri updater (Section 3.4) to query the latest release version and download update assets programmatically.
- **Version pinning.** Older releases remain available indefinitely, allowing users to pin to a specific version if required by organizational policy.

**Secondary channel: Homebrew (macOS) and Winget (Windows).**

For technical users who prefer command-line package managers, ALR is distributed through Homebrew (macOS) and Winget (Windows). These channels use a formula or manifest that downloads the same DMG or MSI from GitHub Releases. The Homebrew formula is maintained in the `autonomus/alr` tap and is updated automatically by the CI pipeline on release. The Winget manifest is submitted to the winget-pkgs community repository and updated on each release.

**Tertiary channel (future): Direct download from alr.dev.**

For users who discover ALR through search or referral rather than GitHub, the project website provides direct download links to the latest GitHub Release assets. The website does not host the binaries itself; it redirects to the GitHub Release CDN. This ensures that download analytics, rate limiting, and CDN caching are handled by GitHub's infrastructure.

**Excluded channels for v1:**

- **macOS App Store.** The App Store requires sandboxing, which conflicts with ALR's file system access patterns for user datasets. Additionally, Apple's 30 percent revenue share and the review process add friction without proportional benefit for a free, open-core application.
- **Microsoft Store.** The Microsoft Store certification process requires MSI packaging (already supported) but also requires compliance with Store-specific API usage policies and imposes a review cycle. Suitable for v2 if user adoption justifies the overhead.
- **Snap Store and Flatpak.** Both Snap and Flatpak introduce sandboxing that restricts file system access. While Flatpak's portals API provides some file picker integration, the resulting constraints on background process management (the Python sidecar) and filesystem access patterns for large datasets create unacceptable friction. AppImage, which has no sandboxing, is preferred for Linux.

### 3.4 Updates

ALR's update mechanism must serve users who are frequently offline. The update strategy is layered:

**Layer 1: Tauri built-in updater (check-for-updates on launch).**

The Tauri framework includes an update mechanism built on `tauri-plugin-updater`. On application launch, the updater queries the GitHub Releases API for the latest release tag and compares it with the installed version. If an update is available, the user is prompted to download it. The updater supports:

- **Full replacement downloads.** The updater downloads the full MSI/DMG/AppImage for the target platform and applies it using the platform's native installer mechanism. On Windows, the MSI is executed with silent flags. On macOS, the `.app` bundle is replaced. On Linux, the AppImage is replaced in place.
- **Background download.** The update asset is downloaded in the background while the user continues working. The update is applied on the next application restart.
- **Signature verification.** Update assets are signed with an Ed25519 key pair. The public key is embedded in the Tauri binary. The updater verifies the signature before applying the update, preventing tampering and man-in-the-middle attacks on the download.

**Layer 2: Offline update via direct download.**

For users who are offline at application launch or who have no internet access on the ALR machine, updates are delivered via direct download on a connected machine and transferred via USB drive or local network. The user downloads the full installer for their platform from the GitHub Releases page on a connected machine, transfers it to the offline machine, and runs it manually. The Tauri updater does not support offline update injection in v1; this is a recognized limitation that is documented in the release notes. The user workflow is:

1. On a connected machine, visit https://github.com/autonomus/alr/releases.
2. Download the MSI/DMG/AppImage for the target platform.
3. Verify the checksum against the published SHA-256.
4. Transfer the file to the offline machine via USB drive.
5. Run the installer. It upgrades the existing installation in place.

**Layer 3: Delta updates (future).**

For users with limited bandwidth, the Tauri updater supports binary diff updates via the `tauri-plugin-updater` with a custom asset server. Instead of downloading the full installer, the updater downloads a binary diff (generated by `bsdiff` or `zstd`-based delta compression) and applies it to the installed version. This reduces update size from ~200 MB to 5–20 MB for patch releases. The delta update feature is not enabled in v1 because:

- GitHub Releases does not natively serve delta artifacts; a custom update server would be required.
- The complexity of generating and verifying deltas across three platforms multiplies CI and testing effort.
- The download size for a full installer (~200 MB) is acceptable for the v1 user base given that major version upgrades are expected at 3–6 month intervals.

Delta updates are targeted for v2.0 and are tracked in the architecture roadmap.

**Update frequency and versioning:**

ALR follows semantic versioning (`major.minor.patch`). Patch releases (e.g., 1.0.0 → 1.0.1) are issued for bug fixes and security patches only. Minor releases (e.g., 1.0.0 → 1.1.0) add backward-compatible features. Major releases (e.g., 1.0.0 → 2.0.0) may include breaking changes. The update mechanism checks for the latest version regardless of the version jump; upgrades across multiple minor versions are supported in a single step.

---

## 4. Alternatives Evaluated

### 4.1 Electron Packaging (electron-builder)

Electron-based packaging was evaluated as an alternative to Tauri bundler. Electron-builder supports the same output formats (MSI, DMG, AppImage, deb) and has a more mature packaging ecosystem. However, Electron was rejected at the architecture level for ALR because:

- **Bundle size.** Electron's bundled Chromium adds approximately 150–200 MB to every distribution compared to Tauri's use of the system WebView (WebView2 on Windows, WKWebView on macOS, WebKitGTK on Linux). For a low-resource target audience, this is unacceptable.
- **Memory footprint.** Electron's baseline memory usage of 150–300 MB reduces the available memory for the Python Knowledge Engine, which itself requires 256–512 MB for model inference.
- **Startup time.** Electron applications typically take 2–5 seconds to cold start on HDDs. Tauri applications start in under 500 ms.

### 4.2 Conda Constructors / Constructor

Anaconda's `constructor` tool can produce platform-native installers that bundle the conda package manager and an environment containing the application and all dependencies. This approach is used by several data science desktop applications. It was evaluated and rejected for ALR because:

- **Bundle size.** A conda environment containing the same dependencies (scikit-learn, Polars, etc.) is typically 400–600 MB due to conda's policy of linking against shared libraries that may not be present on the target system. PyInstaller produces a bundle approximately half the size.
- **Startup latency.** Conda environments must initialize the conda package manager on first launch, which adds 5–10 seconds of startup time. PyInstaller has no such initialization step.
- **Update complexity.** Updating a conda environment requires either downloading a full new environment or running `conda update` commands, which add complexity compared to the Tauri updater's integrated flow.

### 4.3 Nuitka

Nuitka is a Python-to-C++ compiler that can produce standalone executables from Python code. It was evaluated as an alternative to PyInstaller for bundling the Knowledge Engine. Nuitka produces faster code (often 2–4× speedup for numerical workloads) but was rejected because:

- **Compatibility gaps.** Nuitka's support for scikit-learn's dynamic module loading and Polars's Rust extension is incomplete. Several critical modules produce compilation errors or runtime failures.
- **Build time.** Nuitka compilation for the full Knowledge Engine stack takes 30–60 minutes per platform. PyInstaller completes in 2–5 minutes.
- **Debugging.** Nuitka-compiled executables produce C-level stack traces that are difficult to map back to Python code. PyInstaller preserves Python traceback information.

### 4.4 Docker

Containerized distribution (Docker Desktop or Podman) was evaluated as a theoretical alternative. Docker provides perfect environment reproducibility and eliminates all dependency conflicts. It was rejected because:

- **User experience.** Docker Desktop requires the user to install and manage Docker, which violates the "no runtime dependencies" requirement.
- **Resource overhead.** Docker adds approximately 1–2 GB of fixed overhead for the VM layer on macOS and Windows.
- **Offline complexity.** Distributing Docker images offline requires registry mirroring or manual image export/import, which is more complex than a native installer.
- **Dataset access.** Containerized applications require volume mounts to access host file systems, adding UX friction for loading datasets.

### 4.5 Web Application / PWA

A progressive web application (PWA) was evaluated as a distribution-free alternative. PWAs require no installer and can be served entirely offline after the initial load via a service worker. ALR's architecture is fundamentally incompatible with web distribution because:

- **Filesystem access.** The File System Access API is not universally supported and does not provide the performance characteristics required for multi-gigabyte dataset loading.
- **Python sidecar.** PWAs cannot execute a Python sidecar process. WebAssembly compilation of Python (Pyodide, CPython WASM) was evaluated but rejected due to 2–5× performance degradation on numerical workloads compared to native.
- **GPU access.** WebGPU and WebGL do not provide the same level of GPU compute access as CUDA or Metal, which are required for scikit-learn and transformer model inference.

---

## 5. Decision

**The ALR packaging and distribution strategy is:**

> **Tauri bundler (MSI/DMG/AppImage) for the application shell, PyInstaller for the Python Knowledge Engine, and GitHub Releases as the primary distribution channel, with Homebrew and Winget as secondary channels. Updates are delivered via the Tauri built-in updater with full-installer replacement; delta updates are deferred to v2.**

This decision is effective for the v1.0 release and is reviewed annually or when a material change in distribution requirements occurs.

---

## 6. Key Justification

The selected strategy satisfies all critical and high-priority requirements while minimizing engineering cost and distribution complexity:

1. **Offline-first by design.** The entire application — Tauri binary, Python sidecar, dependency closure — is contained within the installer. No network access is required at install time, at first launch, or during ongoing use. Updates are the only network-dependent operation, and they are entirely user-initiated and user-controlled.

2. **No runtime dependencies.** The user never installs Python, Rust, Node.js, or any package manager. PyInstaller eliminates Python dependency management. Tauri eliminates Node.js and Rust from the user's machine. The distribution is self-contained.

3. **Cross-platform coverage.** MSI (Windows), DMG (macOS), and AppImage (Linux) cover approximately 98 percent of the desktop operating system market. Each format is the recommended or dominant distribution mechanism for its platform.

4. **Small download and install footprint.** The total download size is approximately 200 MB (MSI/DMG/AppImage + PyInstaller payload), rising to approximately 350 MB on disk. This meets the stretch target for download size and is within the acceptable install footprint threshold.

5. **CI-friendly toolchain.** Both the Tauri bundler and PyInstaller are command-line tools that integrate into GitHub Actions without manual intervention. The build pipeline produces reproducible artifacts with checksums and signatures.

6. **Path to v2 enhancements.** The Tauri updater framework supports delta updates, which will be activated in v2.0 without changing the packaging architecture. App Store distribution is not precluded; the MSI and DMG formats are accepted by the Microsoft Store and macOS App Store respectively, should the decision be revisited.

---

## 7. Consequences

### 7.1 Positive Consequences

- **Low user friction.** The download-install-run workflow is familiar to users of any desktop application. No account creation, no activation, no dependency installation.
- **Enterprise readiness.** MSI format with silent install support allows deployment via Group Policy or MDM solutions such as Intune and Jamf. Checksums enable compliance verification.
- **Auditability.** The entire packaging pipeline is defined in code (Tauri `tauri.conf.json`, PyInstaller `.spec` file, CI workflow YAML). Anyone can reproduce a release from source.
- **User autonomy.** Users choose when to update. They can remain on an older version indefinitely, which is important for organizations with change management processes.

### 7.2 Negative Consequences and Mitigations

| Consequence | Severity | Mitigation |
|---|---|---|
| Large single-file download (~200 MB) compared to a modular or streaming installer. | Medium | The download size is unavoidable given the scikit-learn and PyArrow dependencies. Compression (UPX, MSI cab compression) minimizes the payload. Users on slow connections can use delta updates (v2) or download via connected machines. |
| PyInstaller bundle must be rebuilt for each platform. CI time increases by approximately 10 minutes per platform. | Low | The PyInstaller build runs in parallel with the Tauri build. Total CI time is approximately 25 minutes per platform, which is acceptable for a project releasing at most monthly. |
| Tauri updater cannot inject updates into an existing installation on Linux AppImage without manual re-download. | Medium | The AppImage is a single file that is replaced atomically. The updater handles this correctly on all supported Linux distributions. The user experience is the same as on Windows and macOS. |
| No delta updates for patch releases in v1. Users with metered connections download the full installer for each update. | Medium | Patch releases are expected to be infrequent (every 2–4 months). The full download size of ~200 MB is acceptable for the v1 user base. Delta updates are prioritized for v2. |

### 7.3 Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| GitHub Releases API rate limiting affects updater queries on shared IP addresses (e.g., enterprise NAT). | Low | Medium | The updater caches the latest version check result for 24 hours. Enterprise users can self-host an update server. |
| PyInstaller bundle is flagged by antivirus software due to packed executable heuristics. | Medium | High | All binaries are code-signed. False positives are reported to AV vendors. The `--onedir` mode (as opposed to `--onefile`) reduces heuristic triggers. |
| macOS notarization failure blocks DMG distribution. | Low | High | Notarization is tested in CI. The Tauri bundler provides detailed error messages for notarization failures. Fallback: distribute unsigned DMG with manual Gatekeeper override instructions. |

---

## 8. Migration Strategy

### 8.1 From Development Builds to v1.0 Packaging

During development, ALR is built and run using `tauri dev` and the Python sidecar is invoked via `cargo run` with the Python path set to a development virtual environment. Migration to the packaging workflow involves:

1. **Week 1–2:** Set up the PyInstaller spec file and validate it against the Knowledge Engine test suite. Produce the first minimal PyInstaller bundle (~50 MB, no ML dependencies) and integrate it into `tauri.conf.json` as a bundled resource.
2. **Week 3–4:** Add full dependency set to PyInstaller. Validate bundle on all three platforms. Measure startup time and disk footprint. Tune excluded modules and UPX compression.
3. **Week 5–6:** Configure the Tauri bundler for MSI, DMG, and AppImage production. Set up code signing certificates for Windows and macOS. Create the CI pipeline in GitHub Actions.
4. **Week 7–8:** Set up the Tauri updater. Configure signing keys. Publish a release candidate to GitHub Releases and test the update flow end-to-end.

### 8.2 Day-1 Release Checklist

- [ ] PyInstaller bundle produces correct output on Windows, macOS, Linux.
- [ ] PyInstaller bundle passes Knowledge Engine integration test suite on all platforms.
- [ ] MSI installs and uninstalls cleanly on Windows 10 and Windows 11 (x64).
- [ ] DMG installs and launches correctly on macOS 12, 13, 14 (Intel and Apple Silicon).
- [ ] AppImage installs and launches correctly on Ubuntu 20.04, 22.04, 24.04; Fedora 38, 39, 40; Debian 11, 12.
- [ ] Tauri updater detects available update and downloads it on all platforms.
- [ ] Code signing certificates are valid for Windows Authenticode and macOS Developer ID.
- [ ] macOS notarization succeeds and Gatekeeper passes.
- [ ] SHA-256 checksums are published for all release assets.
- [ ] Homebrew formula is updated and tested.
- [ ] Winget manifest is submitted and validated.

---

## 9. Rejected Alternatives Summary

| Alternative | Reason for Rejection | Future Potential |
|---|---|---|
| Electron + electron-builder | 150–200 MB additional bundle size from Chromium; higher memory usage; slower startup. | None — Tauri is architecturally superior for this use case. |
| Conda constructor | 2× larger bundle size; slower startup; complex update flow. | Low — PyInstaller is strictly better for single-application bundles. |
| Nuitka compilation | Incomplete compatibility with scikit-learn and Polars; excessive build time; poor debuggability. | Medium — if Nuitka compatibility matures, may be reconsidered for performance-critical builds. |
| Docker containers | Requires Docker runtime; violates no-dependency UX requirement; dataset access friction. | None — fundamentally incompatible with desktop application UX. |
| PWA / web distribution | Cannot run Python sidecar natively; filesystem access limited; GPU access degraded. | None — architectural incompatibility with offline ML workloads. |
| macOS App Store (v1) | Sandbox restrictions block file system access patterns; revenue sharing; review delays. | High — suitable for v2 with adjusted sandboxing strategy. |
| Microsoft Store (v1) | Certification process overhead; Store API policy compliance. | Medium — suitable for v2 if adoption justifies investment. |
| Snap / Flatpak | Sandboxing interferes with dataset file access; background process management constraints. | Low — AppImage covers the Linux market without sandboxing restrictions. |

---

## 10. Architecture Traceability

This TDR maps to the following ALR architecture elements:

| Architecture Element | Relationship |
|---|---|
| **ALR Desktop Shell (Tauri)** | The Tauri bundler packages this component. The Tauri updater runs within this component's process. |
| **Python Knowledge Engine** | Bundled by PyInstaller. Invoked as a sidecar process by the Tauri shell. |
| **Local Storage Layer** | Not directly packaged, but the installer must preserve the data directory across upgrades. The Tauri bundler's resource handling ensures this. |
| **Network Abstraction Layer** | The Tauri updater is the only network-dependent component. All other functionality operates offline. |
| **Security Subsystem** | Code signing (Windows Authenticode, macOS Developer ID) and update signature verification (Ed25519) are part of the packaging integrity model. |

### 10.1 Related Decisions

| Decision | Relationship |
|---|---|
| [TDR-002-LOCAL-DATA-STORAGE] | Determines the on-disk layout that the packaging must preserve across upgrades. |
| [TDR-003-SIDECAR-PROTOCOL] | Defines the IPC protocol between the Tauri shell and the PyInstaller-bundled Python sidecar. |
| [TDR-004-CI-CD] | CI/CD pipeline must produce and sign the packaging artifacts defined in this TDR. |
| [TDR-005-GPU-ACCELERATION] | GPU library dependencies (CUDA, Metal) must be included in the PyInstaller bundle if enabled. |

---

## 11. Appendices

### 11.1 Glossary

| Term | Definition |
|---|---|
| **AppImage** | A portable application format for Linux that bundles all dependencies in a single file. |
| **DMG** | Apple Disk Image, the standard distribution format for macOS applications outside the App Store. |
| **GitHub Releases** | GitHub's feature for publishing versioned software artifacts with release notes. |
| **MSI** | Microsoft Installer, the Windows component-based installer format. |
| **NSIS** | Nullsoft Scriptable Install System, a lightweight Windows installer format. |
| **PyInstaller** | A tool that bundles Python applications into standalone executables. |
| **Sidecar** | A separate process managed by the main application, in this case the Python Knowledge Engine. |
| **Tauri Bundler** | The packaging tool built into the Tauri framework that produces platform-native installers. |
| **UPX** | Ultimate Packer for Executables, a compression tool for binary executables. |
| **Winget** | The Windows Package Manager CLI tool. |

### 11.2 References

1. Tauri v2 Documentation — Bundler and Updater: https://v2.tauri.app/start/distribute/
2. PyInstaller Manual — Spec File, Bundling Strategies: https://pyinstaller.org/en/stable/
3. GitHub Releases API — Asset Management: https://docs.github.com/en/rest/releases
4. Microsoft MSI Installer — Silent Installation: https://learn.microsoft.com/en-us/windows/win32/msi/command-line-options
5. AppImage — Packaging Best Practices: https://docs.appimage.org/
6. Homebrew — Formula Cookbook: https://docs.brew.sh/Formula-Cookbook
7. Winget — Submitting Packages: https://learn.microsoft.com/en-us/windows/package-manager/winget/submit-package
8. Semantic Versioning Specification: https://semver.org/
