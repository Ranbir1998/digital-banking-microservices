# sdlc-write-tests — reference: Conventions per test runner

> Part of the `sdlc-write-tests` skill. Read the part for the project's runner — and Playwright, the
> API contract tests or JMeter when the spec has those rows — before you write the tests.

## Conventions

### Playwright
- One spec file per user flow, named `<flow>.spec.ts`.
- Page objects under `e2e/pages/`.
- Use `test.step` to bracket each AC with its ID.
- Visual regression snapshots stored in `e2e/__snapshots__/`; updates require PR review.

### Pytest
- File layout mirrors source: `tests/unit/`, `tests/integration/`, `tests/contract/`.
- Fixtures in `conftest.py` per package.
- Use markers: `@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.contract`.
- Parametrize edge cases; do not duplicate test bodies.
- The Test ID is in the function name (`test_us_1234_ac_3_cancels_order`): G1's AC evidence check reads
  the JUnit report, which records the name.

### JUnit (Java / Kotlin)
- Layout per the build: `src/test/java/<package>/<Unit>Test.java`, mirroring `src/main/java`.
- JUnit 5 (`org.junit.jupiter`); `@DisplayName("US-####.AC-n …")` carries the AC id, and so does the
  METHOD NAME (`us1234Ac3CancelsOrder`): Surefire and Gradle reports record the method, and G1's AC
  evidence check reads those reports; `@ParameterizedTest`
  for edge cases. Keep JUnit 4 or TestNG where the project already uses it.
- G1 runs the build's `test` phase (Maven, Surefire) or `test` task (Gradle) with JaCoCo attached — the
  build needs no JaCoCo config. Failsafe `*IT` tests run at `verify`, which G1 does not run: an
  integration test that needs no deployed environment belongs in `test`.

### xUnit / NUnit / MSTest (.NET)
- One test project per production project: `tests/<Project>.Tests/`, referencing `Microsoft.NET.Test.Sdk`
  and `coverlet.collector` (both in every `dotnet new xunit|nunit|mstest` template). G1 needs
  coverlet.collector for the coverage gate, and fails with a message when it is missing.
- `[Fact]` / `[Theory]` + `[InlineData]` for edge cases; the AC id in the method name (`Us1234_Ac3_…`), which
  the `.trx` report records and G1's AC evidence check reads.
- G1 runs `dotnet test` on the solution at `dotnetWorkingDirectory` (or on each test project when
  there is no single solution there).

### Jest / Vitest
- Co-locate as `*.spec.ts` next to the unit under test.
- Use `describe('<unit>', …)` blocks per public function/component.
- The Test ID is in the test title (`it('US-1234.AC-3 cancels a paid order', …)`): G1's AC evidence check
  reads the JUnit report (jest-junit / Vitest's junit reporter), which records the title.
- No snapshot tests for logic — only for stable rendered UI fragments.

### API contract testing (default — the stack's runner with AI-generated assertions)
- For every new or modified endpoint, generate contract tests in the project's one test runner (Tool
  Matrix): Python — Pytest; Java / Kotlin — JUnit 5 + RestAssured or MockMvc; .NET — xUnit +
  `WebApplicationFactory`; TypeScript — Jest / Vitest + supertest. Never Pytest in a non-Python repo:
  a `.py` test there makes G1 detect Python and run its Python test job, which fails.
- One test per `(operation, response_code)` pair: build the request from the OpenAPI example,
  call the API, assert the response status and schema match the spec.
- Python: `tests/contract/test_<resource>_contract.py` with `@pytest.mark.contract`; the other stacks
  follow their test layout above (e.g. `src/test/java/.../<Resource>ContractTest.java`).
- Reads `docs/api/openapi.yaml` to derive expected shapes; no separate runner needed.

### Schemathesis / Dredd (optional — opt in per project)
- Only when the project enables the property-based contract layer per `agent.md §12.5`.
- Run against `docs/api/openapi.yaml` as part of the integration stage.
- Fail the build on any property-based counter-example until a regression test is added.

### JMeter
- Scripts checked in under `perf/<flow>.jmx`.
- One scenario per perf SLO declared in the spec.
- Targets (p95, p99, throughput) come from the spec; thresholds enforced in CI.
