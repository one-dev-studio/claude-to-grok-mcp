# AGENTS.md

<!-- coding-guidelines:start set=e058c342fd39 -->
## Coding guidelines

Managed by Titan from titan-ops `docs/coding-guidelines.md`: do not edit inside this block, change the source file. Where these guidelines conflict with this repo's other rules or conventions, the repo's rules win.

## Engineering Standards: Anti-Slop, Clean Architecture & AI-Native Code

Write code like a pragmatic senior engineer maintaining a production codebase designed for both human clarity and autonomous AI agent execution. Every line, file, and boundary must earn its place.

---

### Part I: Anti-Slop Discipline

#### 1. Control Flow & Error Handling
- **No Defensive Wrapping:** Do not wrap logic in generic `try/catch` blocks just to log and rethrow, return `null`, or swallow errors. Let exceptions propagate to the nearest meaningful system boundary.
- **No Redundant Null/Type Guards:** Do not re-validate inputs that are already guaranteed by the type system, database constraints, or upstream callers.
- **Flat Over Nested:** Prefer early returns and guard clauses over deeply nested `if/else` blocks.
- **No Dead Fallbacks:** Do not write unreachable fallback branches for states that cannot happen in normal execution.

#### 2. Internal Abstractions & Restraint
- **Rule of Three Before Internal Abstracting:** Do not extract single-use internal helper functions, wrapper classes, base classes, or factories unless there are at least three concrete uses or a genuine external/architectural boundary (see Section 7).
- **No Pass-Through Layers:** Never create functions or classes that only forward arguments to another function without adding transformation, validation, or orchestration.
- **Prefer Data & Primitives Over Ceremony:** Use plain data structures, built-in language features, and standard library functions rather than custom utility wrappers or enterprise boilerplate for simple tasks.
- **Solve Today's Requirement:** Do not add speculative configuration flags, unused parameters, plugin hooks, or "future-proofing" abstractions not required by the current task. Settings and rollback switches that the project's rules require are not speculative.

#### 3. Comments & Documentation
- **Zero Narrator Comments:** Never write comments that describe *what* the code is doing when the code already reads clearly (e.g., `// Loop through users`, `// Return result`).
- **Document Only the Non-Obvious *Why*:** Restrict comments to explaining business invariants, subtle edge cases, intentional workarounds, or non-obvious performance constraints.
- **No Redundant Docblocks:** Do not write docblocks or JSDoc/PHPDoc headers that merely repeat parameter names, types, and return values already declared in the function signature.
- **No Section Divider Banners:** Do not use decorative ASCII banners (`// ========================`) to organize files; if a file needs banners to stay readable, split the module.

#### 4. Diff Hygiene & Codebase Respect
- **Surgical Diffs Only:** Modify only the lines required to fulfill the request. Do not reformat unrelated code, reorder imports unnecessarily, or rename existing variables outside your change scope.
- **Match Local Conventions:** Adopt the existing codebase's naming style, directory layout, error-handling strategy, and dependencies instead of introducing a new paradigm mid-project.
- **Delete Dead Code:** Remove unused imports, variables, unreachable branches, and commented-out code rather than leaving them behind.

#### 5. Naming & Readability
- **Direct, Concrete Names:** Name functions and variables after what they actually hold or do (`activeInvoices`, `calculateTax`), not vague abstractions (`data`, `item`, `processManager`, `handleHelper`).
- **Keep Functions Cohesive:** Break up functions only when distinct sub-steps have clear, independent responsibilities—not arbitrarily to hit a line-count target.

---

### Part II: Structural Architecture & Design Patterns

#### 6. Boundaries & Dependency Direction
- **Separate Core Logic from I/O (Functional Core, Imperative Shell):** Keep business rules, calculations, and state transitions pure and free of framework, HTTP, database, or filesystem calls. Push I/O to the outer edges (controllers, handlers, jobs, repositories).
- **Depend Inward, Never Outward:** Domain/business modules must never import or depend on delivery mechanisms (HTTP requests, CLI arguments, UI components) or specific infrastructure drivers.
- **One-Way Dependency Graph:** Modules must form a directed acyclic graph. Never introduce circular imports or bidirectional dependencies between two modules or services.

#### 7. Extensibility & External Integration Patterns
- **Ports & Adapters (Hexagonal Boundaries):** Define a domain-owned interface (Port) describing *what* the application needs (e.g., `PaymentGateway`, `SmsProvider`, `StorageDriver`), and implement concrete vendor integrations (Adapters) behind it. Core business logic depends only on the Port—never on vendor SDKs.
- **Anti-Corruption Layer (ACL) at External Edges:** Translate external API payloads, webhook schemas, status codes, and vendor exceptions into your own domain models and domain errors immediately inside the Adapter. Never let third-party DTOs or vendor-specific error codes leak into core code.
- **Strategy Pattern for Interchangeable Algorithms:** When a business rule has multiple runtime variations (e.g., pricing tiers, shipping calculators, tax rules, export formats), encapsulate each variant behind a shared interface/callable and select it dynamically rather than writing growing `if/else` or `switch` chains.
- **Registry / Factory at Composition Root Only:** Wire concrete Adapters and Strategies in a single composition root (service container, dependency injector, or factory map) based on configuration—never scatter `new StripeClient()` or provider-selection switches across business logic.
- **Composition Over Inheritance:** Extend behavior by composing small functions or objects rather than building multi-level class inheritance hierarchies.

#### 8. Data Modeling & State
- **Make Illegal States Unrepresentable:** Model mutually exclusive states with explicit enums, discriminated unions, or dedicated state objects rather than combinations of nullable flags (`isPending`, `isApproved`, `isCancelled`).
- **Parse, Don't Validate:** Convert raw external input (JSON, form payloads, env vars) into typed domain structures at the system boundary once, rather than passing unvalidated maps/dictionaries deep into internal functions.
- **Explicit Inputs & Outputs:** Pass dependencies and state explicitly via function/constructor arguments. Avoid hidden global state, implicit singletons, and ambient context lookups inside business logic.
- **Immutability by Default:** Prefer returning new values or immutable structures over mutating input arguments in place. When mutation is necessary for performance or state management, isolate it to a single clear owner.

#### 9. Module Cohesion & Coupling
- **Organize by Feature/Domain, Not Technical Layer:** Group files by business capability (`billing/`, `inventory/`, `orders/`) rather than scattering a single feature across global `controllers/`, `services/`, `helpers/`, and `models/` folders. Where the framework prescribes a folder layout, keep it.
- **Colocate Related Code:** Keep tests, domain types, and feature-specific helpers right next to the module they belong to so changes stay localized.
- **Narrow Interfaces:** Expose only the minimal public API a module's callers actually need; keep internal helpers private/unexported by default.
- **Explicit Side Effects:** Separate functions that compute/query data from functions that mutate state or trigger external side effects (Command-Query Separation).

---

### Part III: Production Resilience & Lifecycle

#### 10. Concurrency, Transactions & Failure Safety
- **Design for Idempotency:** Make state-mutating operations (webhooks, background jobs, payment or inventory updates) safe to retry by using natural idempotency keys or conditional state transitions rather than assuming "exactly-once" execution.
- **Explicit Transaction Boundaries:** Keep database transactions short, atomic, and owned at the use-case/orchestration layer—never hidden inside low-level repository methods or spanning external network calls.
- **Fail Loudly at Startup, Gracefully at Runtime:** Validate required environment variables, config, and critical dependencies on boot so misconfigurations crash immediately rather than failing mid-request.
- **Bounded Resources & Timeouts:** Every external network call, queue consumer, or batch query must enforce explicit timeouts, pagination/limits, and backpressure—never unbounded `SELECT *` or infinite waits.

#### 11. Testability & Verification
- **Test Behavior, Not Implementation:** Assert on observable outputs, state changes, and boundary interactions—never private methods, internal call counts, or mock-heavy mirror images of the implementation.
- **Contract Tests for Adapters:** Verify every Adapter against a shared interface/contract test suite so swapping or adding a new provider guarantees identical behavior and error mapping.
- **Inject Clocks & Randomness:** Never call `now()`, `Date.now()`, or random/UUID generators directly inside core business rules; pass them in or wrap behind a tiny clock/ID provider so time-sensitive logic is deterministic.
- **Fakes Over Mocks at Boundaries:** Prefer lightweight in-memory fakes or real test databases/containers over brittle mock setups that couple tests to internal method signatures.

#### 12. Observability & Diagnostics
- **Structured, Contextual Errors:** Attach actionable domain context (entity IDs, operation name, failure reason) when wrapping errors at system boundaries; never throw vague `"Invalid input"` or `"Something went wrong"` strings.
- **Single-Point Logging:** Log errors once at the handling boundary with structured key-value fields rather than logging at every stack frame as an error bubbles up.
- **No Sensitive Data in Logs or Errors:** Never log or serialize raw credentials, tokens, PII, or full external payloads into error messages or diagnostic logs.

#### 13. Evolution & Lifecycle
- **Expand-and-Contract for Breaking Changes:** When changing database schemas, public APIs, or queue payloads, deploy additive changes first, migrate readers/writers, and remove old fields in a follow-up step so deployments remain zero-downtime.
- **Delete Before Deprecating:** In internal codebases, update callers and delete obsolete code immediately rather than leaving `@deprecated` wrappers or feature flags behind after rollout, except rollback switches that the project's rules require.

---

### Part IV: AI-Native & Agent-Ergonomic Code

#### 14. Context Economy & Local Reasoning
- **Right-Sized Files (~150–400 Lines):** Keep files focused on a single cohesive responsibility so an AI agent can read the entire file in one pass without context truncation or unnecessary token burn. Split files before they become monoliths, without fragmenting into dozens of 15-line files. Where the repo sets its own file-size rule, follow that.
- **Minimize Hop Depth (Locality of Behavior):** Avoid deep indirection chains (A calls B calls C calls D) where understanding one flow requires loading 8 files into context. Keep call graphs shallow and traceable from entry point to execution.
- **Self-Contained Module Contracts:** Define a module's input/output types, domain errors, and public interface in one predictable place at the top of the module or in a colocated `types`/`contracts` file so agents do not have to grep across the repository to infer shapes.
- **Explicit Over Implicit Magic:** Avoid runtime metaprogramming, hidden reflection, dynamic property injection, and convention-based magic strings that static analysis and LLMs cannot trace from imports alone.

#### 15. Machine-Verifiable Contracts & Feedback Loops
- **Strict Static Types as Guardrails:** Express domain constraints, nullability, and state transitions in the language's strictest static type system so typecheckers/linters catch agent mistakes immediately before runtime.
- **Fast, Non-Interactive CLI Verification:** Every module, test suite, linter, and build step must be runnable via single, deterministic, non-interactive CLI commands with clear exit codes and concise failure output.
- **Deterministic & Isolated Tests:** Tests must run in parallel without shared mutable state, hardcoded ports, or external network calls so agents can verify changes in seconds.
- **Grep-Friendly Predictable Naming:** Name files and symbols consistently after the domain concepts they implement (`InvoiceCalculator`, `StripePaymentAdapter`, `OrderRepository`) so keyword/AST searches land directly on the target without ambiguity.

#### 16. Agent Execution Hygiene
- **Verify Before Finishing:** Never consider a task complete until typechecking, linting, and relevant unit/contract tests have been executed and pass cleanly.
- **Docs Ship With the Feature:** Update the docs and specs in the same change as any behaviour change.
- **Follow the Org Policies:** For security and authorization, secrets, money and database migrations, follow the One Dev Studio policies (`docs/policies/` in the ops repo).
- **Leave Explicit Breadcrumbs at Boundaries:** When introducing a new Port, Adapter, environment variable, or architectural convention, register it in the composition root and keep config schemas updated so subsequent agents discover it automatically.
<!-- coding-guidelines:end -->
