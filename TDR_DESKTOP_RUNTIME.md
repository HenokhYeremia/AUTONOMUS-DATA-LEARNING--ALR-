# TDR: Desktop Runtime

| Field | Value |
|---|---|
| **TDR ID** | TDR-001 |
| **Title** | Desktop Runtime Framework Selection |
| **Status** | Accepted |
| **Date** | 2026-07-05 |
| **Authors** | ALR Architecture Team |
| **Approvers** | Runtime Architecture Board |
| **Stack Trace** | ALR → Runtime Layer → Desktop Runtime |

---

## Context

The Autonomous Learning Runtime (ALR) project requires a desktop container that hosts the User Layer — eight TypeScript modules providing the graphical interface for learners interacting with autonomous learning agents. This desktop runtime is the bridge between the operating system and the TypeScript-driven frontend, and must integrate intimately with the Rust-based Runtime Layer that handles all core computation, agent orchestration, and data management.

The hardware profile for ALR is intentionally constrained: target machines run as low as 2–4 GB of RAM, with modest CPUs and potentially integrated graphics. This is a deliberate architectural constraint rooted in the principles of hardware independence and educational accessibility — the system must run on the kind of budget hardware found in schools, libraries, and developing regions. Every megabyte of binary size and every megabyte of runtime memory consumption directly impacts the number of machines on which ALR can viably operate.

Additionally, the ALR system is designed as an offline-first application. Learners in remote or under-resourced environments cannot be expected to have reliable internet connectivity. The desktop runtime must therefore operate fully disconnected from any network, bundling all required assets locally and making no runtime CDN or cloud dependencies.

The desktop container must also enable living visualizations: real-time chart updates, animated agent state diagrams, interactive data exploration views, and reactive UI components that reflect the internal state of learning agents as they train and evolve. This places demands on the rendering capabilities of the chosen framework, requiring a modern webview or equivalent that supports hardware-accelerated rendering, Canvas/WebGL APIs, and responsive layout.

Cross-platform support is non-negotiable. The three primary target operating systems are Windows (10 and later), macOS (Ventura and later), and Linux (Ubuntu 22.04+, Fedora 38+, and derivatives). The runtime must deliver a native look and feel on each platform without requiring separate codebases or platform-specific UI toolkits.

The chosen framework must also provide a clean, maintainable bridge between Rust and TypeScript. Since the ALR Runtime Layer is implemented entirely in Rust, the desktop runtime must be able to invoke Rust functions from TypeScript UI code and vice versa, with low latency and minimal boilerplate. This communication channel is critical for passing training metrics, agent state, user commands, and configuration data between the computational backend and the visual frontend.

---

## Requirements

The following requirements govern the selection of the desktop runtime framework. Each requirement is assigned a unique identifier for traceability throughout this decision record and into downstream architectural documentation.

- **[R1] Low Memory Footprint:** The runtime must operate within a baseline memory consumption of no more than 80 MB at idle, and must not exceed 200 MB under normal interactive use on target hardware with 2–4 GB total system RAM. This is a hard upper bound derived from the constraint that ALR must share the machine with an operating system, possibly a web browser, and other educational applications simultaneously.

- **[R2] Minimal Binary Size:** The installed application bundle (including the runtime executable, all shared libraries, and the packaged frontend assets) must not exceed 50 MB. This constraint ensures that ALR can be distributed via USB drives, local network shares, or low-bandwidth connections, and can be installed on machines with limited disk capacity (e.g., 64 GB eMMC storage found on budget laptops).

- **[R3] Full Offline Operation:** The runtime must support 100% offline functionality. No assets — including JavaScript frameworks, CSS libraries, fonts, icons, or webview runtime components — may be fetched from a content delivery network or any remote server at build time or runtime. All dependencies must be bundled or vendored within the application package.

- **[R4] Rust + TypeScript Integration:** The framework must provide a first-class, bidirectional communication mechanism between Rust code (the Runtime Layer) and TypeScript/JavaScript code (the User Layer). This mechanism must support asynchronous calls, structured data passing (serde-compatible JSON or similar), and error propagation across the language boundary. The integration must not require foreign function interface (FFI) glue code, C bindings, or manual serialization layers.

- **[R5] Cross-Platform Native Rendering:** The runtime must render with the operating system's native webview engine on each target platform — WebView2 on Windows, WKWebView on macOS, and WebKitGTK on Linux. This requirement ensures that the application adopts the native visual style, font rendering, accessibility APIs, and input handling of each OS without emulation or theming hacks.

- **[R6] Living Visualization Support:** The runtime must support hardware-accelerated rendering for real-time data visualizations, including but not limited to: animated SVG, HTML5 Canvas 2D, WebGL, and WebGPU (where available). Frame rates of at least 30 FPS must be achievable for visualizations involving up to 10,000 data points updating at 10 Hz. The runtime must not throttle or degrade animation performance due to the webview container architecture.

- **[R7] Security Isolation:** The runtime must provide a security model that isolates the webview from the host system, preventing arbitrary shell access, filesystem traversal, or code injection from the rendered frontend. All privileged operations (filesystem I/O, process spawning, network access) must be gated behind an explicit API that requires invocation from the Rust backend with user consent where appropriate.

- **[R8] Developer Ergonomics:** The framework must support hot-reload development workflows, standard web debugging tools (DevTools protocol), and a straightforward build pipeline that integrates with existing Rust and TypeScript toolchains (Cargo, npm/pnpm, Vite or esbuild). Learning curve for developers already familiar with Rust and modern TypeScript should be minimal.

- **[R9] Maintainability and Ecosystem:** The framework must be actively maintained, have a stable API surface, a community of sufficient size to ensure long-term viability, and an open-source license compatible with the ALR project's licensing strategy. Preference is given to frameworks with a proven track record of production use in cross-platform desktop applications.

- **[R10] Accessibility:** The runtime must support standard web accessibility APIs (ARIA, keyboard navigation, screen reader integration) as exposed through the operating system's native webview, without requiring additional abstraction layers or proprietary accessibility bridges.

---

## Alternatives Evaluated

Five desktop runtime frameworks were evaluated against the requirements above. The following subsections present each alternative with its advantages and disadvantages relative to the ALR context.

---

### Tauri

**Version Evaluated:** Tauri v2.x (current stable at time of evaluation)

**Description:** Tauri is a framework for building desktop applications with a Rust backend and a webview frontend. The backend is implemented as a Rust binary that creates a system-native webview window and communicates with the frontend through a command-based IPC mechanism. Tauri v2 introduced mobile support, plugin system improvements, and enhanced security models.

#### Advantages

- **Binary Size (~5 MB):** Tauri produces exceptionally small binaries. The base application bundle — comprising the Rust executable, the system webview runtime (already present on the OS), and the packaged frontend assets — typically measures between 3 and 8 MB for a production-grade application. This satisfies [R2] with an order of magnitude to spare. No Chromium or Blink engine is bundled; the application leverages the webview engine already installed on the host operating system.

- **Memory Baseline (~50 MB):** At idle, a Tauri application consumes approximately 40–60 MB of RAM, depending on the complexity of the frontend. Under active use with living visualizations, memory consumption typically stays below 150 MB. This satisfies [R1] comfortably, leaving the majority of the system's 2–4 GB RAM available for the ALR Runtime Layer, agent computations, and the operating system itself.

- **Rust-Native Backend:** Tauri's backend is written in Rust and exposes its core APIs — window management, filesystem access, shell commands, and more — through Rust traits and structs. Custom commands are defined as Rust functions annotated with `#[tauri::command]`, and are callable from TypeScript via the `@tauri-apps/api` package. This is a natural fit for ALR's Rust-based Runtime Layer, enabling direct integration without intermediate languages or processes [R4].

- **Bidirectional IPC:** The Tauri command API uses a JSON-based IPC mechanism over a webview message bridge. Commands are asynchronous by default, support structured data serialization via serde, and propagate Rust errors back to TypeScript as structured error objects. This design allows the User Layer to call into the Runtime Layer for agent state queries, training metrics, configuration reads, and filesystem operations with minimal latency (typically sub-millisecond for simple commands).

- **Security Model:** Tauri implements a capabilities-based security model. Each command must be explicitly allowed in the application's capability configuration, and the frontend cannot access system resources outside of the declared allowlist. By default, no shell access, filesystem read/write, or network access is granted. This satisfies [R7] and aligns with ALR's user sovereignty and security principles.

- **Offline-First by Default:** Tauri bundles all frontend assets (HTML, JavaScript, CSS, fonts, images) into the application binary at compile time. No network requests are made at runtime unless explicitly programmed. This satisfies [R3] natively — there is no mechanism in Tauri that requires CDN access or remote asset loading.

- **Cross-Platform via System Webviews:** Tauri uses WebView2 on Windows, WKWebView on macOS, and WebKitGTK on Linux. These are the webview engines provided by the operating system, which means the application automatically adopts the native font rendering, scrollbar styling, input handling, and accessibility tree of each platform. This satisfies [R5] and [R10] without additional effort.

- **Active Ecosystem:** As of mid-2026, Tauri has over 80,000 GitHub stars, a core team of maintainers employed by a foundation-backed entity, hundreds of community plugins, and a growing ecosystem of tools (CLI, VS Code extension, create-tauri-app scaffolding). The v2 release stabilized the plugin API and introduced mobile targets, indicating a healthy long-term trajectory [R9].

- **Web Standard Frontend:** The frontend of a Tauri application is a standard web application. Any TypeScript framework — React, Vue, Svelte, Solid, or vanilla — can be used. This allows the ALR User Layer to use its existing TypeScript ecosystem (Vite, D3.js, Chart.js, Tailwind CSS) without modification, and supports standard web debugging via the OS webview's DevTools [R8].

#### Disadvantages

- **System Webview Fragmentation:** Because Tauri relies on the operating system's native webview, behavioral differences between WebView2 (Edge Chromium-based), WKWebView (Safari/WebKit-based), and WebKitGTK can surface. CSS rendering, JavaScript engine quirks, and Web API availability can vary. Mitigation requires cross-platform testing and progressive enhancement or polyfill strategies. This is a known cost of the system webview approach.

- **Limited Native API Surface:** Tauri's core API surface is intentionally smaller than Electron's. Features like system tray, global shortcuts, auto-updater, and deep link handling require the plugin system. While most common desktop APIs are covered (window management, filesystem, shell, clipboard, notifications), edge-case OS-specific features may need custom Rust plugins. This is mitigated by Tauri's plugin system, which allows the ALR team to write custom Rust plugins for any missing functionality.

- **WebView2 Distribution on Windows:** On Windows 10 (prior to specific cumulative updates) and Windows 11, WebView2 may not be pre-installed. Tauri supports an evergreen WebView2 bootstrapper that downloads and installs the runtime if absent, but this requires a one-time network connection during installation. For fully offline deployment scenarios, the WebView2 runtime can be bundled alongside the application (adding approximately 2 MB to the installer). This is a solvable operational concern rather than an architectural limitation.

- **Community Maturity vs. Electron:** While Tauri's ecosystem is growing rapidly, it is less mature than Electron's. The plugin catalog, while expanding, does not yet cover every conceivable desktop integration. The ALR team may need to author custom Rust plugins for certain niche requirements. The risk is low because the team has Rust expertise and the plugin API is well-documented.

---

### Electron

**Version Evaluated:** Electron 30+ (current at time of evaluation)

**Description:** Electron is the dominant framework for cross-platform desktop applications using web technologies. It bundles the Chromium rendering engine and Node.js runtime into a single executable, providing a full browser environment for the application frontend.

#### Advantages

- **Mature Ecosystem:** Electron has the largest ecosystem of any desktop webview framework. Thousands of packages, extensive documentation, a massive community, and decades of collective production experience. Any desktop integration need is likely already addressed by an existing Electron package. [R9]

- **Comprehensive Native API:** Electron provides a vast API surface covering virtually all desktop operating system capabilities: system tray, global shortcuts, auto-updater, native file dialogs, notifications, power monitor, screen capture, menu bar customization, and more. No plugin system is needed — these APIs are built into the core framework.

- **Consistent Rendering:** Because Electron bundles its own Chromium build, rendering behavior is identical across all platforms. CSS, JavaScript, and Web API behavior do not vary by operating system, eliminating cross-platform webview fragmentation as a concern.

- **DevTools Maturity:** Chrome DevTools are the industry standard for web debugging, and Electron provides them out of the box with full feature parity. Performance profiling, memory inspection, network monitoring, and element inspection are immediately available.

#### Disadvantages

- **Binary Size (100+ MB):** An Electron application bundles the entire Chromium renderer, V8 JavaScript engine, and Node.js runtime. The base binary size is approximately 100–150 MB for a minimal application, ballooning to 200–300 MB with typical dependencies. This exceeds [R2] by a factor of 5–10 and is fundamentally incompatible with the ALR hardware constraints. This single requirement is a hard rejection criterion.

- **Memory Baseline (200+ MB):** Electron's baseline memory consumption at idle is approximately 150–250 MB, with typical usage consuming 300–600 MB. On a 2 GB machine, this leaves insufficient memory for the ALR Runtime Layer, agent computation, and the operating system. This violates [R1] at a fundamental architectural level.

- **Chromium Bundle Redundancy:** On Windows and macOS, the user already has a Chromium-based browser installed (Edge on Windows, Chrome or Edge on macOS). Bundling a second Chromium instance is wasteful of disk space, memory, and CPU cycles. The ALR application does not need a full browser engine — it needs a webview.

- **Not Rust-Integrated:** Electron is Node.js/JavaScript native. Integration with Rust requires a sidecar process or Node native addon (via napi-rs), adding complexity, IPC overhead, and deployment concerns. While possible, this is not a first-class integration path and does not match the architectural goal of a tight Rust + TypeScript coupling [R4].

- **Security Surface Area:** Electron's security model is notoriously complex. Node.js integration, `nodeIntegration`, `contextIsolation`, `sandbox`, and `preload` scripts form a matrix of security options that must be carefully configured. Misconfiguration can lead to arbitrary code execution in the renderer process. While Tauri is not immune to security concerns, its capabilities-based model is simpler to reason about.

---

### Qt (PySide / QML)

**Version Evaluated:** Qt 6.x with PySide6 and QML

**Description:** Qt is a mature C++ application framework with bindings for Python (PySide) and QML (Qt Modeling Language), a declarative UI language. It provides native rendering on all desktop platforms with a consistent, non-web technology stack.

#### Advantages

- **True Native Rendering:** Qt renders directly to the operating system's native graphics APIs (Direct3D on Windows, Metal on macOS, Vulkan/OpenGL on Linux), not through a webview. This provides maximum rendering performance and the truest native look and feel. [R5] satisfied at the highest level.

- **Comprehensive Widget Set:** Qt provides a complete set of native widgets — buttons, tables, trees, tabs, menus, dialogs — that match the platform's native appearance without CSS or theming. This is a mature, production-proven UI toolkit with decades of refinement.

- **High Performance Graphics:** Qt Quick (QML with Scene Graph) delivers hardware-accelerated 2D and 3D rendering with frame rates exceeding 60 FPS even on modest hardware. For living visualizations [R6], Qt provides a compelling rendering pipeline.

#### Disadvantages

- **Non-TypeScript Frontend:** Qt's primary UI languages are C++ (Qt Widgets) and QML (Qt Quick). Neither is TypeScript. Building the ALR User Layer — eight existing TypeScript modules — in QML or C++ would require a complete rewrite of the frontend, discarding the existing TypeScript ecosystem (Vite, D3.js, Reactivity libraries, etc.). This is an unacceptable architectural regression. [R4] and [R8] are violated.

- **Framework Heaviness:** The Qt framework libraries (QtCore, QtGui, QtWidgets, QtQml, QtQuick, etc.) total approximately 50–100 MB of shared libraries. While smaller than Electron, this is significantly larger than Tauri's negligible framework footprint. Deployment on Windows requires bundling the relevant Qt DLLs or using a static build (which complicates licensing).

- **Python Binding Complexity (PySide):** Using PySide6 to interface with Qt from Python would add yet another language to the ALR stack, which is currently Rust + TypeScript. Integrating a Python runtime alongside Rust adds process management overhead, memory consumption, and deployment complexity. If using C++ directly instead of Python, the team would need C++ expertise, increasing the skill set requirements.

- **License Considerations:** Qt is available under GPL, LGPL, and commercial licenses. The LGPL option allows dynamic linking without open-sourcing the application, but compliance requires careful management of shared library distribution. This introduces legal overhead not present with MIT/Apache-licensed alternatives.

- **No Rust Integration Path:** Qt has no first-class Rust integration. While `rust-qt` bindings exist via CXX, they are community-maintained and lag behind Qt releases. Seamless Rust ↔ UI communication — a core requirement [R4] — is not achievable without significant glue code.

---

### Flutter Desktop

**Version Evaluated:** Flutter 3.x with Dart and the Flutter Desktop (Windows, macOS, Linux) stable channel

**Description:** Flutter is Google's cross-platform UI toolkit that renders using its own Skia-based graphics engine rather than platform widgets or webviews. Desktop support was promoted to stable in Flutter 3.0.

#### Advantages

- **Fast Rendering:** Flutter's Skia engine provides 60 FPS rendering with custom widgets, eliminating webview overhead. Living visualizations [R6] render smoothly, and the widget system is highly customizable.

- **Single Codebase, Multiple Platforms:** Flutter Desktop extends the mobile Flutter model to desktop, offering a single Dart codebase that targets Windows, macOS, Linux, and potentially future platforms.

#### Disadvantages

- **Dart Runtime:** Dart is a language not present in the ALR stack. Introducing Dart means adding a new language, runtime, package ecosystem, and build toolchain. The eight TypeScript modules of the User Layer would need to be rewritten in Dart. This violates the architectural principle of TypeScript for the User Layer. [R4] cannot be satisfied.

- **Immature Desktop Support:** While Flutter Desktop is stable, its desktop platform support is significantly less mature than Tauri, Electron, or Qt. API coverage for desktop-specific features (system tray, file dialogs, window management, menu bar) is limited compared to native desktop frameworks. Many features require community-maintained packages with varying quality.

- **No Direct Rust Integration:** Flutter communicates with native code through FFI (Foreign Function Interface) via `dart:ffi` or platform channels. Integrating with the Rust Runtime Layer would require writing C-compatible FFI wrappers in Rust, generating Dart FFI bindings, and managing memory across the language boundary. This is far more complex than Tauri's `#[tauri::command]` approach. [R4] is a challenge.

- **Application Size:** Flutter Desktop applications are approximately 10–15 MB for a minimal build, rising to 30–50 MB with typical dependencies. While better than Electron, this is larger than Tauri's ~5 MB baseline. The Skia engine and Dart runtime contribute to this footprint.

- **Native Look and Feel:** Flutter renders its own widgets using Skia, bypassing the platform's native widget toolkit. While Flutter can approximate native styling, the result is never truly native. Buttons, scrollbars, text selection, and input handling behave identically across platforms because they are rendered by Flutter, not by the OS. This means the application does not automatically adopt OS-specific visual conventions or accessibility features [R5] and [R10].

---

### Avalonia

**Version Evaluated:** Avalonia 11.x

**Description:** Avalonia is a cross-platform .NET UI framework that renders using SkiaSharp, similar to Flutter. It targets Windows, macOS, and Linux, and uses XAML for UI definition with C# for application logic.

#### Advantages

- **Cross-Platform .NET:** For teams already invested in the .NET ecosystem, Avalonia provides a familiar development model with XAML-based UI and C# logic. It supports MVVM architecture patterns and has a growing community.

- **Skia Rendering:** Like Flutter, Avalonia uses Skia for custom rendering, providing consistent visuals across platforms and hardware-accelerated graphics.

#### Disadvantages

- **.NET Dependency:** Avalonia requires the .NET runtime (or a self-contained deployment). The .NET runtime adds approximately 50–80 MB to the application bundle, and self-contained deployments are larger. This conflicts with [R2] (binary size limit).

- **C# Requirement:** Avalonia applications are written in C#. The ALR User Layer is eight TypeScript modules. Rewriting these modules in C# is not feasible and contradicts the architectural decision to use TypeScript for the User Layer. [R4] is violated because there is no Rust ↔ C# integration path; a separate process or FFI bridge would be required.

- **No Rust Integration:** There is no first-class mechanism for integrating Rust code with an Avalonia application. Communication would require an inter-process bridge (e.g., a Rust sidecar with stdin/stdout JSON-RPC or a gRPC service), adding latency, deployment complexity, and failure modes that a single-process architecture avoids. [R4] cannot be satisfied.

- **Non-Native Rendering:** Like Flutter, Avalonia renders its own widgets via Skia rather than using the platform's native widget toolkit. The application will not have a native look and feel on any platform [R5]. Accessibility support depends on the SkiaSharp accessibility bridge, which is less mature than native webview accessibility.

- **Desktop Community Size:** Avalonia's community and ecosystem are smaller than those of Tauri, Electron, or Qt. Plugin availability, third-party libraries, and community support for desktop-specific features are more limited. Long-term viability risk is higher. [R9] is a concern.

---

## Decision

**Adopt Tauri v2+ as the desktop runtime framework for the Autonomous Learning Runtime.**

This decision is effective immediately and governs all future development of the desktop container for the ALR User Layer. The Rust binary generated by Tauri will serve as the host process that creates the application window, manages the system webview, and provides the command API bridge to the TypeScript User Layer modules.

The Tauri application will be structured as a Cargo workspace member within the existing ALR Rust codebase, with the TypeScript frontend living in a `/web-ui` directory at the repository root. The Tauri Rust binary will link against the ALR Runtime Layer crates, allowing direct function calls from Tauri commands into the agent runtime, data store, and configuration subsystems.

The frontend will use the existing TypeScript modules with no framework migration. Vite will serve as the build tool, outputting static assets that are compiled into the Tauri binary via the `tauri build` process. Communication between the User Layer and the Runtime Layer will occur exclusively through Tauri's `invoke` command API, with structured JSON payloads serialized via serde on the Rust side and parsed via the `@tauri-apps/api` client on the TypeScript side.

---

## Key Justification

The following architectural reasons support the decision to adopt Tauri v2+.

### 1. Memory and Binary Size Constraints Are Satisfied with Headroom

Tauri is the only evaluated framework that meets both [R1] (~50 MB memory baseline) and [R2] (~5 MB binary size) without compromise. Electron exceeds both constraints by an order of magnitude. Qt, Flutter, and Avalonia each add 50–100 MB of framework overhead. On the target hardware of 2–4 GB RAM, every megabyte counts. Tauri's approach of leveraging the system's existing webview runtime eliminates the single largest contributor to bloat — a bundled browser engine.

### 2. Native Rust+TypeScript Integration

ALR's stack is Rust (Runtime Layer) and TypeScript (User Layer). Tauri is the only framework evaluated that treats Rust as a first-class backend language and TypeScript as a first-class frontend language, with a dedicated command API for bidirectional communication. The `#[tauri::command]` macro and the `@tauri-apps/api` package provide a type-safe, asynchronous, serialization-native bridge that requires no FFI, no sidecar process, and no manual message parsing. This is architecturally aligned with the ALR stack to a degree that no other framework approaches.

### 3. Offline-First Architecture by Default

Tauri bundles all frontend assets into the binary at compile time. There is no mechanism that fetches runtime assets from a network. The system webview is pre-installed (or installable via a bundled bootstrapper). This satisfies [R3] without configuration, without special build modes, and without architectural workarounds. The ALR application can be installed and operated on a machine that has never been connected to the internet.

### 4. Cross-Platform via System Webviews with Native Rendering

By delegating rendering to the operating system's native webview engine, Tauri ensures that the application presents with the native visual style, font rendering, scrollbar styling, and input handling of the host platform. The application window, title bar, menus, and dialog chrome are rendered by the OS, not by a cross-platform abstraction layer. This provides a level of native integration that frameworks using custom rendering (Flutter, Avalonia, Qt Quick) cannot match.

### 5. Living Visualization Support via Standard Web APIs

The system webviews used by Tauri — WebView2, WKWebView, and WebKitGTK — all support hardware-accelerated Canvas 2D, WebGL, SVG animation, and CSS transitions. The ALR User Layer can use D3.js, Chart.js, or custom Canvas-based rendering to produce real-time visualizations of agent training progress, loss curves, network topology diagrams, and data distributions. Because the frontend is a standard web application, any web-based visualization library is available without adaptation.

### 6. Security Architecture Matches ALR Principles

Tauri's capabilities-based security model aligns with ALR's principles of user sovereignty and data privacy. The application declares which system resources each window or command may access; by default, nothing is permitted. The Rust backend mediates all privileged operations, ensuring that the TypeScript frontend cannot bypass security controls. There is no `nodeIntegration` flag to misconfigure, no `remote` module to disable, and no preload script security surface. The model is simple, auditable, and aligned with the principle of least privilege.

### 7. Ecosystem Trajectory and Community Confidence

Tauri's rapid growth (80,000+ GitHub stars, v2 stabilization with mobile support, corporate foundation backing) indicates a healthy and sustainable project. The plugin ecosystem, while not as vast as Electron's, covers the essential desktop integration needs and provides a clear extension mechanism for custom requirements. The framework is mature enough for production use — evidenced by its adoption in commercial and open-source projects — while still being lightweight enough to satisfy ALR's hardware constraints. The risk of ecosystem stagnation is low, and the MIT/Apache 2.0 dual license is compatible with ALR's licensing strategy.

---

## Consequences

### Positive

- **Lightweight Distribution:** The ALR desktop application installer will be approximately 5–15 MB, enabling distribution via USB drives, email attachments, local network shares, and low-bandwidth downloads. Users with limited storage or slow internet connections are not excluded.

- **Resource Efficiency:** The runtime leaves 1.5–3.5 GB of system RAM available for actual computation — agent training, data processing, visualization rendering — rather than consuming it for browser engine overhead. This directly enables the ALR goal of running autonomous learning agents on modest hardware.

- **Stack Alignment:** The development team works entirely in Rust and TypeScript, with no additional languages, runtimes, or build systems. A Rust developer can write a Tauri command and a TypeScript developer can invoke it, each working in their native language and toolchain. Cognitive overhead is minimized.

- **Security Simplicity:** The capabilities-based model is straightforward to audit and maintain. New system resource access is explicitly granted by adding entries to a capability file, not by navigating complex security configuration matrices. This reduces the risk of security regressions during development.

- **Web Standard Frontend:** The ALR User Layer TypeScript modules run in a standard webview with no framework-specific constraints. Existing TypeScript libraries, build tools, and development workflows continue to work without modification. The team benefits from the entire web ecosystem.

### Negative

- **System Webview Behavioral Differences:** CSS rendering, JavaScript engine behavior, and Web API availability can differ between WebView2 (Chromium-based), WKWebView (WebKit-based), and WebKitGTK. Bugs that manifest on one platform may not reproduce on another, increasing testing complexity.

  - **Mitigation:** Adopt a progressive enhancement strategy. Use standard web APIs with known cross-platform support (MDN's "Baseline" or "This is a web standard" classification). Run automated integration tests on all three platforms in CI. Use CSS feature queries (`@supports`) for platform-specific styling where needed. Maintain a browser compatibility matrix in the project documentation.

- **Limited Native API Surface vs. Electron:** Tauri's core API does not include some native desktop features out of the box (e.g., global shortcuts, system tray icons, custom title bar behavior on macOS). While plugins exist for most of these, some edge cases may require custom Rust plugin development.

  - **Mitigation:** The ALR team has Rust expertise and can author custom Tauri plugins for missing functionality. The plugin API is stable and well-documented in Tauri v2. For the initial ALR release, the required API surface is limited (window management, filesystem access, clipboard, notifications) and is fully covered by core Tauri APIs.

- **WebView2 Bootstrap on Outdated Windows:** Windows 10 systems without recent cumulative updates lack the WebView2 runtime. Tauri's embedded bootstrapper requires a one-time network connection to download it. For fully offline machines, the installer must include the WebView2 runtime.

  - **Mitigation:** Embed the WebView2 Evergreen Bootstrapper (~2 MB) in the ALR installer for offline scenarios. Document the network requirement for the standard installation path. This is a one-time cost at installation, not a runtime dependency.

- **Debugging Tool Variance:** Each platform's webview DevTools are different — Edge DevTools on Windows, Safari Web Inspector on macOS, and WebKitGTK Inspector on Linux. Developer experience is not uniform across platforms.

  - **Mitigation:** Default development on Windows (Edge DevTools, which are closest to Chrome DevTools). Use the Tauri dev server with Vite for hot-reload during development. For cross-platform debugging, rely on standardized console output and logging. The ALR development environment can standardize on Windows for UI work while using macOS and Linux for platform-specific testing.

### Mitigation Summary

All identified negative consequences have practical mitigations that do not require architectural changes. No consequence is severe enough to outweigh the positive benefits of the decision. The mitigations are incorporated into the ALR development plan and will be tracked as tasks in the project backlog.

---

## Migration Strategy

Because the ALR project is in its initial development phase and no prior desktop runtime framework has been adopted, this decision represents a greenfield choice rather than a migration. The following strategy ensures a clean adoption of Tauri v2+ from the outset.

### Phase 1: Scaffolding (Week 1)

1. Initialize a Tauri v2 project within the ALR repository using `create-tauri-app` or by manually setting up the Cargo workspace member.
2. Configure the Tauri Rust crate with dependencies on the ALR Runtime Layer crates.
3. Set up the frontend build pipeline with Vite and the existing TypeScript modules.
4. Verify that `cargo tauri dev` launches the application window with a minimal UI.

### Phase 2: Bridge Implementation (Week 2)

1. Define the initial set of Tauri commands that mirror the Runtime Layer's public API (agent status, metric queries, configuration read/write, filesystem operations).
2. Implement the `@tauri-apps/api` client wrappers in the TypeScript User Layer.
3. Write integration tests that invoke each command from TypeScript and verify the response on the Rust side.

### Phase 3: Visualization Pipeline (Week 3)

1. Port the living visualization prototypes to run in the Tauri webview context.
2. Verify that Canvas 2D and WebGL rendering achieve 30+ FPS with target data volumes.
3. Test window resize behavior, fullscreen mode, and multi-monitor support.

### Phase 4: Platform Testing (Week 4)

1. Build and test the application on Windows 10, Windows 11, macOS Ventura/Sonoma, and Ubuntu 22.04/24.04.
2. Verify native look and feel on each platform (font rendering, scrollbar styling, input handling, window chrome).
3. Document any platform-specific differences or required polyfills.

### Phase 5: Distribution and Installer (Week 5)

1. Configure `tauri build` for production builds on all three platforms.
2. Set up code signing for Windows (Authenticode) and macOS (notarization).
3. Test installation on a clean machine (no webview runtime pre-installed) to verify the WebView2 bootstrapper flow on Windows.
4. Create an offline installer variant that bundles the WebView2 runtime.

### Future: Mobile (If Needed)

Tauri v2 includes mobile support for iOS and Android. If the ALR project expands to mobile targets in the future, the existing Tauri architecture can be extended without a framework migration. The same Rust backend and TypeScript frontend code would target mobile webviews, with platform-specific adjustments to the UI layout and capabilities. This is a future consideration and does not affect the current decision.

---

## Rejected Alternatives

The following alternatives were evaluated and rejected. Each rejection reason is grounded in the requirements defined in this document.

### Electron

**Rejection Reason:** Violates [R1] and [R2] at a fundamental architectural level. Electron's bundled Chromium engine results in a 100+ MB binary and a 200+ MB memory baseline, making it incompatible with the target hardware constraint of 2–4 GB RAM. No amount of optimization can reduce these numbers because the Chromium bundle is a fixed cost of the framework. Electron also lacks first-class Rust integration, requiring sidecar processes or native addons that add complexity and IPC overhead.

**Status:** Rejected (hard constraint violation)

### Qt (PySide / QML)

**Rejection Reason:** Requires a non-TypeScript frontend (QML or C++), which would necessitate a complete rewrite of the eight TypeScript User Layer modules. The Qt library footprint (50–100 MB) is large relative to Tauri's ~5 MB. No first-class Rust integration path exists. Additionally, the Qt licensing model (GPL/LGPL/commercial) introduces legal overhead that the ALR project prefers to avoid.

**Status:** Rejected (stack language mismatch)

### Flutter Desktop

**Rejection Reason:** Requires Dart as the frontend language, which is not present in the ALR stack. The TypeScript User Layer modules cannot be reused. No direct Rust integration path exists; communication requires FFI wrappers and manual binding generation. Desktop platform support is less mature than Tauri. Application size (10–50 MB) is larger than Tauri. Custom Skia rendering means the application does not adopt native platform aesthetics or accessibility.

**Status:** Rejected (stack language mismatch, immature desktop support)

### Avalonia

**Rejection Reason:** Requires C# and the .NET runtime, neither of which is part of the ALR technology stack. The .NET dependency adds 50–80 MB to the application bundle. No Rust integration path exists outside of a sidecar process. Custom Skia rendering prevents native look and feel. The community and ecosystem are smaller than those of Tauri, presenting long-term viability concerns.

**Status:** Rejected (stack language mismatch, .NET dependency)

---

## Architecture Traceability

This decision record traces to the following ALR architectural principles and constraints:

| Principle / Constraint | How Tauri Satisfies It |
|---|---|
| **Hardware Independence** (runs on 2 GB RAM machines) | ~50 MB memory baseline leaves ~1.5 GB for the Runtime Layer, agent computations, and OS. Target hardware of 2–4 GB RAM is fully supported. |
| **Offline Primary** (no cloud dependency) | All assets are bundled in the binary. No runtime network requests. WebView2 bootstrapper is a one-time install concern only. |
| **User Sovereignty** (no telemetry, no data exfiltration) | Capabilities-based security model defaults to zero permissions. All privileged operations are gated behind explicit Rust commands. No telemetry is built into the framework. |
| **Educational Transparency** (local-first, inspectable) | The application runs entirely locally. Users can inspect the frontend code via webview DevTools. The Rust backend is open-source and auditable. |
| **Cross-Platform Support** (Windows, macOS, Linux) | System webview on each platform provides native rendering and accessibility. Single codebase targets all three platforms. |
| **Technology Stack Alignment** (Rust + TypeScript) | Tauri is the only framework that treats Rust as a first-class backend language with a dedicated TypeScript IPC bridge. No additional languages or runtimes are introduced. |

---

## References

1. Tauri v2 Documentation. https://v2.tauri.app/
2. Tauri GitHub Repository. https://github.com/tauri-apps/tauri
3. WebView2 Documentation (Microsoft). https://learn.microsoft.com/en-us/microsoft-edge/webview2/
4. WKWebView Documentation (Apple). https://developer.apple.com/documentation/webkit/wkwebview
5. WebKitGTK Documentation. https://webkitgtk.org/
6. ALR Architecture Overview (ARCHITECTURE.md) — In-repo reference for Runtime Layer design.
7. ALR User Layer Specification — In-repo reference for the eight TypeScript modules.

---

## Document Metadata

| Property | Value |
|---|---|
| **File** | `TDR_DESKTOP_RUNTIME.md` |
| **Version** | 1.0.0 |
| **Last Modified** | 2026-07-05 |
| **Review Cadence** | Annual, or upon significant ecosystem changes |
| **Owner** | ALR Architecture Team |
