## Plan review: none

- Writer: agy
- Writer model: gemini-helium-high
- Run: 2026-12-18T21:31:35Z
- Candidate: 7bf815dc8748d5eed7889860dd04030ccc05e14e
- Effort: medium
- Lenses: plan
- Skipped: astra (incomplete: no final plan verdict line)
- Lines: 94
- Digest: e145c6a990f0247b

**Verdict: revise the plan before implementation.** The proposed threat model needs expansion. I found three P1 and seven P2 gaps. The private desktop and Job Object approach is sound, but the current acceptance criteria leave several failure paths unproved.

### P1 findings

1. **P1.** WSL cancellation does not guarantee Windows process-tree termination.

   **Path:** An operator interrupts `tools/prove.py`, its timeout expires, or its Linux parent is killed while Windows tests are running.

   **Evidence:** traced `tools/prove.py:226-259`, `tests/test_boundary.py:39-71`, `todo/07-windows/TODO-01-windows-services.md:892-896`. The existing supervision contract registers nested process groups and handles abrupt termination. The proposed wrapper specifies process-group cleanup without establishing how Windows learns that its WSL owner disappeared.

   Require Windows-side parent-loss detection, an independent deadline, preservation of the existing Linux process-group registration contract, and bounded teardown. Test timeout, Ctrl+C, abrupt parent death and normal exit with surviving grandchildren. Verify actual Windows process termination.

2. **P1.** The planned wiring leaves existing Windows test launches outside isolation.

   **Path:** A developer runs individual test modules or launches the SDK suite through Linux Python under WSL.

   **Evidence:** traced `tools/build.py:125-139`, `tests/test_ui.py:3184-3190,8219-8233,9269-9286`, `tests/test_seed.py:167-227`, `todo/07-windows/TODO-01-windows-services.md:886,897`. Linux Python discovery cannot place subsequently launched Windows executables on a private desktop merely by wrapping its own invocation. Direct Windows module execution also bypasses the proposed outer wrapper.

   Inventory every supported Windows test launch, including direct execution of generated app tests and gallery tests. Route them through the shared launcher and test both suite-level and standalone entry points.

3. **P1.** Desktop and Job Object setup failures have no explicit fail-closed contract.

   **Path:** Desktop creation fails because of access rights or desktop heap exhaustion, an enclosing job restricts nesting, or assignment fails after suspended process creation.

   **Evidence:** traced `todo/07-windows/TODO-01-windows-services.md:892-899`. [CreateDesktopW](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-createdesktopw) can reopen an existing desktop. [AssignProcessToJobObject](https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-assignprocesstojobobject) imposes nesting restrictions. A suspended process that failed assignment remains outside the launcher's job.

   Require explicit desktop access rights, non-inheritable ownership handles, collision-resistant naming, and refusal without visible fallback. Terminate and reap an unassigned suspended child directly. Cover failure at every resource acquisition and resume step, including cancellation between creation and assignment. Address abrupt launcher death during that interval through atomic job assignment where supported.

### P2 findings

4. **P2.** Concurrent pipe readers do not establish safe handle inheritance or bounded completion.

   **Path:** A test spawns a long-lived descendant inheriting stdout or stderr and exits successfully, or parallel launches inherit each other's pipe writers.

   **Evidence:** traced `todo/07-windows/TODO-01-windows-services.md:892,896-899`. [CreateProcessW](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessw) normally inherits every inheritable handle when inheritance is enabled.

   Restrict inheritance with `STARTUPINFOEXW` and `PROC_THREAD_ATTRIBUTE_HANDLE_LIST`. Supply valid stdin, close parent copies of child endpoints immediately, and terminate remaining job members before waiting for pipe EOF. Test simultaneous large binary streams, inherited writers, parallel launches and broken output consumers.

5. **P2.** WSL path and environment translation lacks a round-trip contract.

   **Path:** `prove.py` runs from Windows scratch storage, an app uses a configurable SDK path, or the operator sets a desktop override in WSL.

   **Evidence:** traced `tools/prove.py:289-317`, `tools/build.py:126-130`, `tools/new_app.py:34-40`. The existing proof runner constructs its own `WSLENV` and supplies already-translated Windows paths. [WSLENV](https://learn.microsoft.com/en-us/windows/wsl/filesystems#share-environment-variables-between-windows-and-wsl-with-wslenv) requires explicit environment bridging.

   Specify translation ownership for executable, wrapper, cwd and path-bearing arguments. Preserve existing `WSLENV` entries and flags, Git configuration, SDK/build paths and desktop settings. Test UNC paths, mounted drives, Unicode, spaces, already-translated paths and missing interop tools. Ordinary Linux execution must remain available.

6. **P2.** The launcher API could discard existing startup semantics and corrupt arguments.

   **Path:** The boundary suite exercises minimized and hidden startup, or an app test passes quoted arguments and paths containing spaces.

   **Evidence:** traced `tests/test_boundary.py:35-37,1366-1381`, `tests/test_apps.py:170-175`, `todo/07-windows/TODO-01-windows-services.md:896`. The boundary suite explicitly supplies `STARTF_USESHOWWINDOW` and `wShowWindow`.

   Define the importable API's supported subprocess semantics. Merge existing startup flags with desktop and standard-handle settings. Use an explicit resolved `lpApplicationName`, mutable Unicode command line, Windows-compatible argument serialization and Unicode environment block. Verify empty arguments, embedded quotes, trailing backslashes, cwd, startup modes and nonzero exit codes.

7. **P2.** Desktop selection precedence and live-test isolation are unspecified.

   **Path:** A developer sets `IMPOSSIBLE_DISPLAY=desktop`, inherits a stale active marker, or requests `--force-private` while CI or visible-mode settings are present.

   **Evidence:** traced `tests/test_live.py:114-125`, `reference/run.py:4,99`, `tools/build.py:131-139`, `todo/07-windows/TODO-01-windows-services.md:892-897`. The live suite explicitly takes mouse and keyboard control. Its environment gate alone cannot move an already-private discovery process onto the input desktop.

   Specify and test a complete precedence table. Validate the actual desktop before trusting the active marker. Separate authorized live execution from private discovery, preserve ordinary CI behavior, and ensure explicit visible mode cannot accidentally disable unrelated containment.

8. **P2.** Green CI and the proposed smoke test can pass without exercising private isolation.

   **Path:** CI follows its intended native bypass, or the launcher silently takes an unintended bypass during local verification.

   **Evidence:** traced `.github/workflows/build.yml:23-38,129`, `todo/07-windows/TODO-01-windows-services.md:892,896-903`. The example command only establishes successful execution and output. It cannot independently establish invisibility, foreground preservation or timeout cleanup.

   Require a real Windows proof with private mode positively selected. Read the child and grandchild desktop names, compare them with the input desktop, verify the original foreground window remains unchanged, and establish that nested launches reuse the same private desktop. A skipped private test must be reported separately from successful private proof. Correct the checkpoint to reflect the actual four Windows and two Linux shards.

9. **P2.** Capture parity has no independent pixel oracle.

   **Path:** Both capture invocations inherit the same private desktop or return identical blank frames.

   **Evidence:** traced `tests/test_ui.py:3338,3449-3468`, `reference/run.py:690-706`, `todo/07-windows/TODO-01-windows-services.md:897,903`. The proposed comparison does not define its rendering path, reference provenance or expected image content.

   Require a deterministic nonblank fixture, independent reference pixels, matching dimensions and decoded pixel comparison at controlled DPI and theme. Prove which desktop produced each capture. Include a planted pixel difference that fails comparison. Keep visible capture behind the existing display authorization.

10. **P2.** The real DPI move can silently degrade into synthetic coverage or an unconditional skip.

    **Path:** A mixed-DPI workstation has monitors with negative coordinates, different work areas or more than two displays.

    **Evidence:** traced `tests/fixtures/test_windows.c:3074-3076,3089-3101,3259-3262,4109-4113`, `todo/07-windows/TODO-01-windows-services.md:897`. The existing fixture uses a DPI override and synthetic `WM_DPICHANGED` messages. Its final success marker does not distinguish real movement from skipped coverage.

    Require a fresh per-monitor-aware window with overrides disabled, enumeration of all usable monitors, selection of a genuinely distinct DPI pair, real movement in both directions and bounded message processing. Assert destination monitor, actual window DPI, delivered DPI event, independently rounded client dimensions and zero logical-size drift on return. Skip only when successful enumeration establishes no eligible pair. Report execution and skip separately, and require mixed-DPI host evidence.

### Threat model disposition

**Revise before acceptance.** Add abrupt owner loss, partial Win32 setup, restricted enclosing jobs, desktop access failures, inherited handles, WSL interop failures, conflicting environment settings and standalone launch paths. Explicitly distinguish desktop visibility isolation from a security sandbox. The launcher runs trusted local programs, and the plan should make no stronger isolation claim.

The review is static against the proposed plan and existing consumers. `tools/private_desktop.py` does not yet exist, so no launcher behavior was executed or assumed proven.

LENS plan: findings
HIGHEST: P1

## Plan review: none

- Writer: agy
- Writer model: gemini-helium-high
- Run: 2026-12-18T21:37:23Z
- Candidate: 7dcb4d610677049977120d4f6554d4c7e9be35aa
- Effort: medium
- Lenses: plan
- Skipped: astra (incomplete: no final plan verdict line)
- Lines: 53
- Digest: f0c65e1c12e626e6

The revised plan closes several first-pass findings, but six gaps remain. The threat model needs two corrections before acceptance. All SDK-relative references below use `todo/07-windows/TODO-01-windows-services.md` for the section.

1. **P1.** Standalone Windows test launches still bypass isolation.

   Path: A developer runs individual GPU, image, text or file-storage tests directly, or through Linux discovery under WSL.

   Evidence: traced `tests/test_gpu.py:85-100`, `tests/test_parts.py:741`, `tests/test_text.py:95-99`, `tests/test_file_storage.py:364-389`. The wiring inventory at `:892,899,902` omits these direct executable launches.

   Expand the threat model and wiring inventory to cover every Windows test executable, including asynchronous launches. Preserve process-control semantics for tests that deliberately kill a child. Require standalone and suite-level regression coverage.

2. **P1.** Abrupt launcher death can orphan an unassigned suspended child.

   Path: The Windows launcher is terminated between successful `CreateProcessW` and `AssignProcessToJobObject`.

   Evidence: traced `:892,898,901`. Direct termination on assignment failure requires the launcher to remain alive. Neither the EOF watcher nor kill-on-job-close protects a child that has yet to enter the job. Windows provides [PROC_THREAD_ATTRIBUTE_JOB_LIST](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute) for creation-time assignment.

   Require atomic job membership at process creation and a failure-injection test that kills the launcher at the creation boundary. Extend the threat model explicitly to this interval.

3. **P2.** Desktop selection accepts unauthorized display settings and insufficiently validates isolation.

   Path: An operator inherits an invalid `IMPOSSIBLE_DISPLAY` value or an active marker while using a different visible desktop.

   Evidence: traced `:892,894,898` and `tests/test_live.py:114-118`. Live execution accepts exactly `vm` and `desktop`. The revised plan bypasses whenever the variable is set. A non-Default name also does not establish invisibility because Windows permits switching the [input desktop](https://learn.microsoft.com/en-us/windows/win32/winstation/desktops).

   Restrict display authorization to supported values. Verify actual private desktop identity against the input desktop and require rejection or fresh isolation when validation fails. Test conflicting settings, invalid values, stale markers and nested launches.

4. **P2.** Fail-closed setup and stream teardown lack required negative tests.

   Path: Desktop creation fails, an enclosing job refuses membership, process resumption fails, or an output consumer closes its pipe during a test.

   Evidence: traced `:894,898,901,905`. The implementation sequence names several protections, but the acceptance tests omit resource-acquisition failures, resume failure, broken consumers and cleanup after partial initialization.

   Require injected failures at each acquisition and resume boundary. Assert bounded completion, no visible fallback, no remaining processes or handles, and correct error propagation. Exercise simultaneous large binary streams and broken consumers.

5. **P2.** Capture parity can pass without proving the intended rendering environments.

   Path: Both capture invocations inherit the same private desktop, or comparison uses two identically incorrect renders.

   Evidence: traced `:894,899,902,905` and `tests/test_ui.py:3692-3698`. The nonblank requirement and planted mismatch establish comparator sensitivity, but the plan does not specify independent reference provenance, desktop identity for each capture, controlled rendering conditions or dimension equality.

   Require independently established expected pixels, matching dimensions, controlled DPI and theme, and recorded capture desktop identities. Keep any visible reference capture behind existing display authorization.

6. **P2.** Cross-DPI movement can report success without proving logical-size preservation.

   Path: A mixed-DPI workstation moves the window successfully while the SDK drops a DPI event or calculates incorrect client dimensions.

   Evidence: traced `:894,899,902,905`, `tests/fixtures/test_windows.c:3254-3262` and `tests/test_boundary.py:1359-1365`. The revised plan requires bidirectional movement and separate execution reporting, but omits the measurable assertions and evidence required to distinguish successful movement from correct resizing.

   Require destination-monitor identity, actual window DPI, delivered DPI events, independently rounded client dimensions, bounded message processing and zero logical-size drift on return. Allow a skip only after successful enumeration establishes no eligible pair. Require evidence from a mixed-DPI host before completion.

LENS plan: findings
HIGHEST: P1
PLAN: revise
