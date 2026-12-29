# Contributing to Sobiv

Start with the smallest reproducible problem. Keep public examples synthetic. For sensitive reports, follow [SECURITY.md](SECURITY.md). Contribution and distribution terms are pending. Do not send material you lack authority to share.

## Where changes belong

| Area | Source of truth |
| --- | --- |
| Workflow and activation description | [Seven standalone folders](skills/) and [contracts](docs/WORKFLOW-CONTRACTS.md) |
| Version, membership and resources | [VERSION](VERSION), [registry](governance/registry.json), [preflight](tools/release_preflight.py) |
| Installation and packaging | [Install guide](docs/INSTALL.md), [installer](tools/install.py), [source allowlist](governance/source-files.txt) |
| Synthetic cases and scoring | [Evaluation guide](evaluations/README.md) and [regression tests](tests/) |
| Architecture and operating limits | [Handbook](docs/HANDBOOK.md), [framework](docs/FRAMEWORK.md) and [standards](docs/STANDARDS.md) |

Inspect applicable repository rules and existing behavior first. Prefer a regression test that fails for the specific defect. Preserve supported alternatives, error order, existing callers and user work. Avoid unrelated formatting and dependency changes. Do not add another discoverable `SKILL.md` in a fixture, hidden directory or example.

## Check a change

Use an isolated, non-administrative macOS workspace with local Git, no credentials, network disabled and a private physical temporary directory. Start with the [pinned optional runtime](docs/INSTALL.md#optional-helpers). Some tests create local Git histories, symlinks and synthetic files in disposable directories. Run from a clean kit root. Use the matching interpreter in place of `python`.

```sh
TEST_TMP=$(mktemp -d "${TMPDIR:?}/sobiv-tests.XXXXXXXX") || exit 1
TEST_TMP=$(cd "$TEST_TMP" && pwd -P) || exit 1
TMPDIR="$TEST_TMP" python -IB -m unittest discover -s tests -v
python -B tools/release_preflight.py
python -B tools/agentkit.py validate-guidance . --filesystem --all-markdown
(cd examples/demo && python -B -m unittest -v)
(cd examples/workspace && node --test tests/orders.test.mjs)
```

For a focused edit use `-p test_install.py` or another affected file with unittest discovery. Check the machine-readable results for warnings, omissions and unknowns. The default preflight does not run the [official validator](docs/HOST-VALIDATION.md#validate-the-artifacts). Supply a verified executable explicitly for release checks. Tests and scripts never authorize a model evaluation.

## Build the two archives

Use the [reviewed file list](governance/source-files.txt) to decide exactly what ships. Keep it sorted with one repository-relative path per line, including itself. Review additions individually. Keep ignored files and generated archives outside the source. From the verified kit root run

```sh
OUT=$(mktemp -d "${TMPDIR:?}/sobiv.XXXXXXXX") && OUT=$(cd "$OUT" && pwd -P) || exit 1
python3 -ISB tools/package.py "$OUT/first"
python3 -ISB tools/package.py "$OUT/second"
diff -r "$OUT/first" "$OUT/second"
(cd "$OUT/first" && shasum -a 256 -c SHA256SUMS)
```

The packager fixes entry order, timestamps and file modes, stores files without compression and checks the bytes it reads back. It refuses unlisted files and occupied output paths. Verify both extractions, internal manifests, portable parity and clean installation separately. Archive hashes establish identity only. Public distribution requires its own authorization.

## Continuous checks

[Deterministic quality](.github/workflows/quality.yml) targets Apple Silicon macOS runners on pushes to main and pull requests. It checks pinned dependencies, source inventory, Python syntax, sensitive patterns, the official validator, references, both Python suites, the Node example, installation recovery and archive reproducibility. Validator dependencies have a [separate lock](governance/locks/validator.txt). Keep the validator source pin aligned with [host validation](docs/HOST-VALIDATION.md).

The workflow uses read-only repository permissions and no persisted checkout credentials. It fetches pinned tooling and dependencies on hosted runners. No step requests model evaluations, uploads artifacts or deploys. A pattern scan can miss sensitive data. Review every outgoing file and commit before distribution.

## Review and maintenance

- Preserve frozen artifacts and prior findings. A derivative with the same skill bytes still needs its own commit and package digests.
- Keep names, folder layout, versions and resource hashes consistent. A reviewed registry change requires updating the installer's registry pin. Do not repin unexpected edits to make a test pass.
- Explain how changed instructions, tools, configuration, fixture inputs or permission boundaries affect earlier evidence. Use [impact analysis](docs/CONTINUOUS-QUALIFICATION.md) before requesting new exposure. Keep all failures visible.
- Include observed checks, remaining limitations and a reversible migration if anything moves. Never include private reviewer returns, logs, authorization records or release credentials. No workflow in this tree publishes or deploys.

The [changelog](CHANGELOG.md) records the current scope and prioritized follow-up work. [Release gates](governance/RELEASE-GATES.md) remain mandatory.
