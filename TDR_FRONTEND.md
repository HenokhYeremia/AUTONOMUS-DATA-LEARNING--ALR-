# TDR: Frontend Framework

- **Status:** Accepted
- **Date:** 2026-07-05
- **Author:** Architecture Team
- **Deciders:** Architecture Team, Core Development Team
- **Category:** Technology Selection
- **Applies to:** Autonomous Learning Runtime (ALR) — Desktop Application
- **Architecture Layer:** User Layer (Tauri Webview)

---

## Context

The Autonomous Learning Runtime (ALR) is a desktop application that enables learners to construct, execute, and reflect upon personalized learning strategies. The application runs inside a Tauri webview on the User Layer. All user interface logic, rendering, and interactivity live in this webview and are written in TypeScript. The Rust runtime handles computation, storage, and real-time data streaming; the frontend is responsible for displaying that data, accepting user input, and orchestrating the visual experience across eight distinct modules and six workspace phases.

The frontend framework decision is one of the most consequential architectural choices in the ALR project. It determines developer ergonomics, application performance, bundle size, memory footprint, and the ease with which we can integrate charting libraries (D3, Observable Plot) for living visualizations. Because the target deployment includes low-resource hardware (constrained CPU and RAM), every byte and every microsecond matters. The framework must also support full offline operation, since the ALR is designed for environments with intermittent or absent network connectivity.

This Technology Decision Record captures the evaluation process, alternatives considered, and the rationale for selecting SolidJS as the frontend framework for the ALR desktop application.

---

## Requirements

The following requirements were derived from the ALR architecture specification, the module definitions, and the hardware constraints. Each requirement is labeled for traceability throughout this document.

| ID | Requirement | Source | Priority |
|:---|:------------|:-------|:---------|
| R1 | **Efficient updates for living visualizations** — charts and graphs must update in real time as the Rust runtime streams new data. Only the affected DOM nodes should change; full subtree re-renders are unacceptable. | Visualization Workspace, Learning Workspace | Critical |
| R2 | **Small bundle size** — the initial JavaScript payload delivered to the Tauri webview must be minimal to ensure fast startup on low-resource hardware. | Hardware Independence constraint | Critical |
| R3 | **Low memory usage** — the framework's runtime overhead must not compound the memory pressure already present on low-RAM machines (e.g., 2–4 GB total system memory, shared with the Rust runtime and OS). | Hardware Independence constraint | Critical |
| R4 | **Seamless D3 / Observable Plot integration** — the framework must not interfere with D3's direct DOM manipulation. Virtual DOM frameworks that reconcile with D3 often require escape hatches or risk rendering conflicts. | Visualization Workspace, Explanation Workspace | Critical |
| R5 | **First-class TypeScript support** — the framework must be written in or designed for TypeScript, with type-safe components, JSX, and a strong type inference system. | Team standard, Preference Manager, Report Generator | High |
| R6 | **Component model supporting 6 workspace phases** — the framework must cleanly compose and switch between Welcome, Profiling, Strategy Selection, Execution, Reflection, and Error phases without unwanted re-renders or state leakage. | Architecture specification (Workspace module) | High |
| R7 | **Support for hierarchical explanation rendering** — the Explanation Workspace renders explanations at three levels (summary, details, technical). The framework must allow conditional expansion without re-rendering sibling content. | Explanation Workspace | High |
| R8 | **Modular lazy-loading** — each of the 8 modules (Workspace, Explorer, Learning Workspace, Visualization Workspace, Explanation Workspace, Report Generator, Session Manager, Preference Manager) should be independently loadable so that unused modules do not block initial render. | Architecture specification | High |
| R9 | **Full offline capability** — no runtime dependency on CDN resources, code-splitting must work offline, and the framework must not require network connectivity for template compilation or hydration. | Hardware Independence constraint, Educational Transparency | Critical |
| R10 | **Ecosystem for common UI patterns** — components for buttons, forms, modals, tabs, and layout primitives should be available or easy to build without reinventing the wheel. | Development velocity | Medium |
| R11 | **Reactivity without a virtual DOM** — the framework should update the DOM directly in response to state changes, avoiding the memory and CPU overhead of a virtual DOM diffing cycle. | R1, R2, R3 combined | Critical |

---

## Alternatives Evaluated

Four major frontend frameworks were evaluated against the requirements above. Each was assessed through the lens of the ALR architecture: a Tauri-hosted, TypeScript-heavy, real-time visualization application targeting low-resource hardware.

### React

React is the most widely adopted frontend framework, with a mature ecosystem, extensive documentation, and a large talent pool. Its component model, JSX syntax, and hooks API are well understood.

**Pros:**
- Largest ecosystem of any frontend framework. Libraries, tools, and community solutions exist for virtually every use case.
- Abundant hiring pool. React developers are widely available.
- React DevTools provides excellent debugging capabilities.
- Extensive documentation and learning resources.
- React 18's concurrent features and `useTransition` could help prioritize urgent UI updates.
- Server-side rendering (SSR) is mature, though less relevant in a Tauri context.

**Cons:**
- **Virtual DOM overhead (R1, R3, R11).** React's reconciliation algorithm compares virtual DOM trees on every state change. For living visualizations that update at high frequency (e.g., a streaming chart receiving data every 100 ms), the diffing cycle consumes CPU cycles that could otherwise drive visualization frames. On low-resource hardware, this overhead is measurable and, in some scenarios, prohibitive.
- **Larger bundle size (R2).** React + ReactDOM produces a baseline bundle of approximately 40 KB (gzipped). While not enormous, this is several times larger than SolidJS's runtime and leaves less headroom for application code and visualization libraries in the Tauri webview.
- **Hydration complexity.** React's hydration model, designed for SSR, adds complexity in a client-only Tauri context. While hydration works, it is a source of subtle bugs (hydration mismatches) that do not exist in frameworks that render directly to the DOM.
- **D3 interop friction (R4).** React and D3 have a well-documented tension. D3 manipulates the DOM directly; React's virtual DOM expects to own the DOM. Developers must use refs, escape hatches (`dangerouslySetInnerHTML`), or third-party libraries like `react-d3-library` to reconcile the two. Every escape hatch bypasses React's safety guarantees and adds maintenance burden.
- **Re-render granularity.** React re-renders entire component subtrees by default unless the developer manually optimizes with `React.memo`, `useMemo`, or `useCallback`. In a visualization-heavy application, incorrect memoization leads to performance regression; correct memoization adds cognitive overhead.

**Requirement Coverage:**

| R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 | R9 | R10 | R11 |
|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:---:|:---:|
| ⚠️ | ❌ | ❌ | ❌ | ✅ | ✅ | ⚠️ | ✅ | ✅ | ✅  | ❌ |

### SolidJS

SolidJS is a declarative JavaScript library for building user interfaces. It uses a fine-grained reactivity model with no virtual DOM. Components compile to real DOM node manipulations, and reactivity is achieved through signals, memos, and effects that track dependencies at the granularity of individual DOM attributes.

**Pros:**
- **No virtual DOM (R1, R3, R11).** SolidJS compiles JSX templates into real DOM manipulations. When a signal changes, Solid updates only the specific DOM node or attribute that depends on that signal. There is no diffing, no reconciliation, no subtree comparison. This is the ideal reactivity model for living visualizations: a streaming data point changes one bar in a bar chart, and exactly that bar's height or color updates — nothing else.
- **Smallest runtime (R2).** SolidJS's runtime is approximately 7 KB (gzipped), dramatically smaller than React (40 KB) and Vue (22 KB). On a Tauri webview loaded from a local filesystem, every kilobyte counts toward startup time, especially on resource-constrained machines.
- **Direct DOM access (R4).** Because SolidJS does not use a virtual DOM, it does not "own" the DOM in the way React does. D3 can attach to DOM nodes, manipulate them, and manage transitions without framework interference. Solid's `ref` mechanism provides direct access to real DOM elements, which is precisely what D3 needs. There is no conflict, no escape hatch, no `dangerouslySetInnerHTML`.
- **JSX syntax (R5).** SolidJS uses JSX, the same syntax as React. TypeScript developers familiar with React can read and write Solid components with minimal adjustment. This reduces the learning curve and makes code examples, patterns, and idioms from the broader JSX ecosystem transferable.
- **Fine-grained reactivity by default (R6, R7).** In Solid, every signal, memo, and effect tracks its dependencies automatically. Components do not re-render as a unit; only the specific expressions that depend on changed signals re-execute. This means that when a user expands a technical explanation in the Explanation Workspace, the summary and detail sections above it do not re-render. When a new data point arrives in the Visualization Workspace, only the chart node that displays it updates.
- **TypeScript native.** SolidJS is written in TypeScript and provides first-class type inference for signals, stores, and components. The developer experience for type-safe code is on par with React.
- **Lazy loading and code splitting (R8).** SolidJS supports `lazy` and `Suspense` for module-level code splitting. Each of the 8 modules can be a lazy-loaded boundary, ensuring that the initial bundle contains only the core framework and the Workspace module, while Explorer, Visualization Workspace, and others load on demand.
- **Offline capable (R9).** SolidJS has no runtime dependency on CDN resources. Templates are compiled at build time (via Solid's compiler, typically integrated into Vite or another bundler), so the application can run fully offline from the first load.
- **Growing ecosystem (R10).** The Solid ecosystem includes Solid UI (accessible component primitives), Solid Router, Solid Testing Library, and community projects like Solid Bootstrap and Hope UI. While smaller than React's, the ecosystem is active and maturing rapidly.

**Cons:**
- **Smaller ecosystem (R10 medium impact).** Compared to React, Solid has fewer third-party component libraries, fewer tutorials, and a smaller community. Teams may need to build some UI primitives from scratch or adapt React-oriented libraries.
- **Fewer developers with Solid experience.** Hiring engineers who already know Solid is harder than hiring React engineers. Mitigated by the fact that JSX familiarity transfers directly, and the Solid learning curve from React is shallow.
- **Less corporate backing.** SolidJS is community-driven without the backing of a large corporation (unlike React/Meta, Vue/independent sponsors, or Svelte/community). This matters for long-term confidence but is mitigated by Solid's stable API and growing adoption in production systems.
- **Fewer debugging tools.** Solid DevTools exists but is less mature than React DevTools. The fine-grained reactivity model also makes the component tree less intuitive to inspect because there is no virtual DOM tree — only real DOM nodes.

**Requirement Coverage:**

| R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 | R9 | R10 | R11 |
|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:---:|:---:|
| ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ |

### Vue

Vue is a progressive frontend framework known for its approachable design, single-file component (SFC) format, and reactive system based on proxies.

**Pros:**
- Good reactivity model using JavaScript proxies, providing automatic dependency tracking similar in spirit to Solid's signals.
- Single-file components (`.vue` files) encapsulate template, script, and style in one file, which some teams find productive.
- Moderate bundle size (~22 KB gzipped runtime + compiler), better than React but larger than Solid.
- Well-documented and mature ecosystem (Vue Router, Pinia, Vuetify, Nuxt).
- Growing adoption in desktop-like applications and Electron/Tauri projects.

**Cons:**
- **Virtual DOM used in rendering.** Vue uses a virtual DOM for its rendering layer, even though its reactivity system is proxy-based. The virtual DOM diffing still occurs on updates, which means the same overhead concerns as React apply for high-frequency visualization updates (R1, R3, R11), albeit with a more efficient diff algorithm.
- **SFC format adds a compilation dependency.** While Vite handles this seamlessly, the SFC format is a departure from JSX and may feel foreign to TypeScript developers accustomed to JSX-based component models. This adds a minor learning overhead.
- **D3 interop requires caution (R4).** Like React, Vue's virtual DOM can conflict with D3's direct DOM manipulation. While developers can use `ref` and `nextTick` to work around this, the integration is not as seamless as Solid's direct DOM model.
- **Less fine-grained than Solid.** Vue's reactivity system re-renders components at the component level, not at the expression level. A component with multiple reactive dependencies re-renders entirely when any one dependency changes, unless manually optimized with `computed` or `v-memo`.

**Requirement Coverage:**

| R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 | R9 | R10 | R11 |
|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:---:|:---:|
| ⚠️ | ⚠️ | ⚠️ | ⚠️ | ✅ | ✅ | ⚠️ | ✅ | ✅ | ✅  | ❌ |

### Svelte

Svelte is a compiler that shifts reactivity from runtime to compile time. It produces vanilla JavaScript that updates the DOM directly, with no runtime framework overhead.

**Pros:**
- **No runtime framework (R2, R3).** Svelte compiles components into imperative DOM update code. The resulting bundle contains only the application logic, with no separate framework runtime. This yields the smallest possible bundle size and the lowest memory overhead.
- **Direct DOM updates (R1, R11).** Like Solid, Svelte updates the DOM directly without a virtual DOM. Reactive statements (`$:`) and store subscriptions ensure that only the affected DOM nodes change.
- **Excellent performance.** Svelte consistently ranks at or near the top of JS Framework benchmarks for both startup time and runtime performance.
- **Scoped styles by default.** Svelte's component model includes scoped CSS without extra tooling.

**Cons:**
- **Different reactivity model (learning curve).** Svelte's reactivity is based on assignments (`count += 1` triggers reactivity; `count = count + 1` does not). Array mutations and object property changes require reassignment or special store patterns. This model, while elegant, differs from the signal/store model used by Solid and React hooks, requiring a mental shift for developers coming from those ecosystems.
- **Smaller ecosystem.** Svelte's ecosystem, while passionate, is smaller than both React and Vue. The availability of third-party component libraries, tooling integrations, and learning resources is more limited.
- **Less corporate backing.** Svelte is community-driven (now under the Vercel umbrella, which provides some backing but less than Meta for React).
- **Less D3 integration documentation.** While Svelte's direct DOM model is friendly to D3 in theory, the practical integration patterns are less documented than React + D3 or Solid + D3 patterns.
- **Svelte 5's runes change.** The shift from Svelte's traditional `$:` syntax to Svelte 5's runes (`$state`, `$derived`, `$effect`) introduces API churn. For a new project, this is manageable, but it indicates an evolving API surface that may change further.

**Requirement Coverage:**

| R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 | R9 | R10 | R11 |
|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:---:|:---:|
| ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ⚠️ | ✅ | ✅ | ❌  | ✅ |

---

## Decision

**Selected framework: SolidJS**

SolidJS is the optimal frontend framework for the ALR desktop application. It uniquely satisfies all critical and high-priority requirements (R1–R9, R11) while imposing only a minor trade-off on ecosystem maturity (R10). Its fine-grained reactivity model, absence of a virtual DOM, minimal runtime size, and seamless D3 interop align precisely with the architectural constraints and module requirements of the ALR.

---

## Key Justification

1. **Fine-grained reactivity eliminates unnecessary rendering.** In the Visualization Workspace, a living line chart receives a new data point every 100 milliseconds. With SolidJS, only the DOM elements that depend on that specific data point update — the chart's line path extends, the axis ticks remain unchanged, the legend remains unchanged, the surrounding controls remain unchanged. In React or Vue, the entire chart component would re-render (or require carefully tuned memoization to avoid doing so). This fine-grained update model is the single most important performance property for the ALR's real-time visualizations.

2. **No virtual DOM reduces memory pressure.** The ALR targets machines with as little as 2 GB of RAM. A virtual DOM maintains an in-memory representation of the UI tree, which doubles the memory required for the DOM (real DOM + virtual DOM). SolidJS avoids this entirely by compiling directly to DOM mutations. On a low-resource machine, every megabyte of memory saved contributes to overall system stability and allows more headroom for the Rust runtime's computation and storage needs.

3. **Smallest runtime enables fast Tauri webview startup.** The SolidJS runtime is approximately 7 KB gzipped — one-sixth the size of React. In a Tauri webview loaded from local storage, this translates to measurable startup time improvement. When combined with code splitting across the 8 modules, the initial load can be as small as the Solid runtime plus the core Workspace module shell.

4. **Direct DOM access provides friction-free D3 integration.** D3 is the de facto standard for web-based data visualization. Its direct DOM manipulation model conflicts with virtual DOM frameworks. SolidJS eliminates this conflict entirely. Developers can pass a D3 selection a Solid ref, and D3 can read, write, and transition DOM nodes without worrying about framework reconciliation. This makes the Visualization Workspace and Explanation Workspace straightforward to implement with industry-standard charting libraries.

5. **JSX syntax minimizes team ramp-up.** The development team has TypeScript and React experience. SolidJS uses JSX — the same syntax, the same expression semantics, the same component composition patterns. Developers can begin contributing to SolidJS components on day one with minimal guidance. The learning curve is limited to Solid's signals and stores API, which is simpler and more intuitive than React hooks with their dependency arrays and closure pitfalls.

6. **Expression-level granularity benefits the Explanation Workspace.** The Explanation Workspace renders explanations at three hierarchical levels (summary, details, technical). With SolidJS, each expansion level is a separate reactive expression. When a user expands the technical section, only the technical section's DOM nodes are created or updated. The summary and details sections above remain untouched. This is the correct behavior out of the box, with no manual optimization.

7. **Build-time compilation ensures full offline operation.** SolidJS, like Svelte, uses a compiler to transform JSX into efficient DOM update code. The Tauri application bundles the compiled output and serves it from the local filesystem. No runtime template compilation, no CDN dependencies, no hydration mismatches. The application is fully offline from the moment it is installed.

---

## Consequences

### Positive Consequences

| Consequence | Impact |
|:------------|:-------|
| **Efficient rendering for living visualizations** | Real-time charts update at signal frequency without frame drops, even on low-resource hardware. |
| **Small bundle size** | Tauri webview loads and renders the application shell in under one second on target hardware. |
| **Seamless D3 interop** | Development velocity on the Visualization Workspace increases because there is no virtual-DOM workaround to maintain. |
| **Low memory footprint** | More memory available for the Rust runtime and for D3's data structures, improving overall application stability. |
| **Expression-level updates protect explanation hierarchy** | The Explanation Workspace's three-tier structure renders efficiently without manual memoization. |
| **JSX familiarity accelerates onboarding** | New team members can contribute to Solid components using their existing React knowledge. |
| **Build-time compilation guarantees offline operation** | No runtime dependencies on external resources; full offline capability from installation. |

### Negative Consequences

| Consequence | Impact | Mitigation |
|:------------|:-------|:-----------|
| **Smaller ecosystem than React** | Fewer pre-built UI component libraries and tools. | Core team can build ALR-specific components (buttons, modals, tabs, layout primitives) that match the application's design system. The growing Solid ecosystem (Solid UI, Hope UI, Solid Bootstrap) provides a foundation. |
| **Fewer developers with Solid experience** | Harder to hire engineers who already know Solid. | JSX expertise transfers directly. The Solid learning curve from React is shallow. Provide a one-day internal workshop on signals, stores, and effects. Document patterns specific to the ALR codebase. |
| **Less mature DevTools** | Debugging reactivity may require more manual effort. | Use Solid's built-in `debug` utilities and browser-based DOM inspection. Invest in logging and tracing for complex reactive chains. The DevTools ecosystem is improving. |
| **Smaller community = fewer Stack Overflow answers** | Problem-solving may take longer for edge cases. | Rely on Solid's official documentation, Discord community, and GitHub discussions. For visualization-specific questions, the D3 community is independent of the framework. |

---

## Migration Strategy

Because the ALR is a greenfield application, there is no legacy frontend to migrate from. **SolidJS will be used from the first commit.** This eliminates migration risk entirely.

The recommended adoption sequence is:

1. **Scaffold the project** using the official SolidJS template with TypeScript and Vite.
2. **Build the core Workspace module** — the shell that hosts the six workspace phases (Welcome, Profiling, Strategy Selection, Execution, Reflection, Error). This establishes the routing, layout, and phase-transition logic using Solid's `Switch`/`Match` components and signal-based state.
3. **Integrate D3 or Observable Plot** in the Visualization Workspace as a proof of concept. Verify that real-time data streaming from the Rust runtime (via Tauri's event system) updates charts without friction.
4. **Implement all 8 modules** as lazy-loaded boundaries. Each module gets its own entry point, loaded via `lazy()` and `Suspense`.
5. **Establish component primitives** (Button, Modal, TabPanel, FormField, Spinner, Toast) in a shared `ui` module, using Solid's `children` utility and portal support.
6. **Implement the Explanation Workspace** with hierarchical expansion, confirming that editing one level does not trigger re-renders in sibling levels.
7. **Performance audit** — use Solid's built-in `onCleanup` and `createMemo` to verify fine-grained updates. Profile bundle size with `vite-plugin-visualizer`. Confirm that the gzipped initial payload stays under 50 KB.

No rollback plan is required because SolidJS is the initial choice. If insurmountable ecosystem gaps were discovered during development, a migration to React or Svelte would be evaluated at that time. However, given the requirement coverage and the ALR's specific constraints, this scenario is unlikely.

---

## Rejected Alternatives

| Alternative | Reason for Rejection |
|:------------|:---------------------|
| **React** | Virtual DOM overhead directly contradicts requirements R1, R3, and R11 (efficient real-time updates, low memory, no virtual DOM). Larger bundle size contradicts R2. D3 interop friction contradicts R4. React's strengths (SSR, huge ecosystem, corporate backing) are either irrelevant in a Tauri offline desktop app or insufficient to outweigh the performance penalties for living visualizations. |
| **Vue** | Despite an excellent reactivity system, Vue still uses a virtual DOM for rendering, inheriting the same fundamental performance concerns as React, even if partially mitigated. The SFC format introduces a syntax departure from JSX that does not provide enough marginal benefit to justify the deviation from the team's TypeScript/JSX expertise. Vue occupies a "middle ground" position that does not excel at any single requirement. |
| **Svelte** | Svelte's performance characteristics are excellent and would satisfy R1–R4 and R11. However, the learning curve for Svelte's assignment-based reactivity model, the smaller ecosystem (even smaller than Solid's for visualization patterns), the API churn introduced by Svelte 5's runes, and the weaker TypeScript inference compared to Solid's native TypeScript support make it a riskier choice. SolidJS achieves the same performance goals with a more familiar syntax and more predictable reactivity model for a team with JSX experience. |

---

## Architecture Traceability

This decision traces to the following architectural principles and constraints defined in the ALR architecture specification:

| Architecture Element | Trace |
|:---------------------|:------|
| **Hardware Independence** | SolidJS's minimal runtime (7 KB), absence of virtual DOM (saving memory), and fine-grained reactivity (reducing CPU usage) directly support the requirement to run on low-resource hardware with 2–4 GB RAM and limited CPU. |
| **Educational Transparency** | Fast UI updates mean that explanations in the Explanation Workspace appear immediately when triggered. The hierarchical expansion model (summary → details → technical) renders each level independently, which SolidJS's expression-level granularity supports without extra code. |
| **User Layer (Tauri Webview)** | SolidJS compiles to standalone JavaScript that loads from the local filesystem with zero network dependencies, making it an ideal match for a Tauri webview in an offline desktop application. |
| **Real-time Data Streaming** | The Rust runtime streams data to the frontend via Tauri events. SolidJS signals can subscribe directly to these events, and the fine-grained reactivity ensures that only the chart elements bound to the incoming data values update. |
| **Module Independence** | SolidJS's `lazy` and `Suspense` APIs map cleanly to the 8 architecture modules, allowing each to be loaded independently and code-split at the module boundary. |

---

## References

1. SolidJS Official Documentation — https://www.solidjs.com/docs/latest
2. SolidJS GitHub Repository — https://github.com/solidjs/solid
3. Tauri Documentation — https://v2.tauri.app/
4. D3.js Official Documentation — https://d3js.org/
5. JS Framework Benchmark (krausest) — https://github.com/krausest/js-framework-benchmark
6. ALR Architecture Specification — `TDR_ARCHITECTURE.md` (pending)
7. ALR Hardware Independence Constraint — `CONSTRAINTS.md` (pending)
