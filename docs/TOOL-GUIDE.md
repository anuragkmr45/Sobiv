# Deterministic utilities

`python -B /trusted/kit/tools/agentkit.py SUBCOMMAND ROOT [options]` emits versioned JSON to stdout. The helper has no product editing or installation operation. Git can refresh its index or consult local settings. Use a disposable, isolated checkout with trusted Git configuration and no network. The caller may redirect output outside the target if authorized; use `--summary` for initial large inventories. Paths may themselves be sensitive; redact before sharing. Helpers must run in a restricted environment and only on trusted Git configuration/checkout state. They are not a filesystem or network sandbox. Do not run on concurrently modified or attacker-controlled filesystems; path checks are not race-proof. Git output is bounded during capture. Use external process and memory limits as well. Git calls have a 45 s timeout. File text reads are capped at 2 MB; path records at 250,000. An invalid or incomplete run must be reviewed, not silently ignored.

| Command | Inputs | What it establishes | Limits |
|---|---|---|---|
| `inventory ROOT [--summary] [--by-directory] [--limit N] [--filesystem]` | Exact Git root or explicitly scoped non-Git root | Tracked and nonignored untracked names, metadata dispositions, HEAD/index/path digests | No worktree content hash/status, no ignored or nested repo enumeration, no reading all source; absent paths are not assumed deleted |
| `modules ROOT` | Inventory | Manifest candidates; npm local-name dependency candidates | No actual workspace glob resolution or native build graph, runtime/external edges unknown; other language manifests are candidates only |
| `validate-guidance ROOT [--doc PATH] [--all-markdown]` | Recognized skills layouts, nested guides, explicit docs | YAML metadata and CommonMark links including defined reference-style links; approximate anchors; untracked targets and duplicate-name warnings | Undefined reference labels, HTML/custom anchors, semantic drift, remote links, command meaning not fully checked. Known unavailable guidance is flagged. This command does not invoke skills-ref |
| `impact ROOT --graph GRAPH --changes CHANGES` | Reviewed graph and explicit changed paths (JSON paths relative to ROOT) | Most specific declared parent for each old and new path, then transitive declared consumers | Reports unavailable module roots; always marks unknown impact; root/cross-cutting files flagged; old/new graphs and dynamic consumers require manual/native review |
| `coverage ROOT --records RECORDS` | Explicit inspection dispositions | Reconciles path records and inspection declarations. Contradictory claims retain the observed inventory count and produce an error | Self-reported evidence, no proof of actual reads; undispositioned paths remain visible |
| `evidence ROOT --records RECORDS` | Claim records | Checks classification, locators, snapshot and observation fields | No proof of semantic accuracy, line/symbol validity or test execution |
| `commands ROOT --records RECORDS` | Explicit command refs | npm-script declaration presence | Make, Gradle, Cargo and other types marked UNCHECKED; no command execution or behavior proof |
| `context ROOT --baseline BASELINE [--doc PATH]` | Approved path→SHA256 baseline of decoded UTF-8 text (BOM removed) | Static guidance checks + changed/missing text compared to explicit baseline | Not a semantic freshness proof; no baseline creation or automatic docs edits |

Input schemas are in `schemas/` and are checked by CLI for structured inputs. `output-envelope.schema.json` covers the common versioned envelope, not every output field. Sample data in `templates/` are not project facts. Prepare reviewed inputs within the authorized root or a disposable fixture; writing those files is not allowed during an audit unless separately approved. For a change range, use the host's safe read-only Git tools to obtain staged, unstaged, committed and untracked changes as applicable, record exact baseline and old/new paths, and review Git configuration/filters. Successful Git enumeration with stderr diagnostics is marked incomplete. Nonportable reserved Windows path aliases and symlink/junction roots are rejected. The CLI intentionally does not invoke `git status` or working-tree diff; `inventory` is not proof of a clean tree.

Exit 0: selected static operation completed without detected errors (warnings/unknown impact may remain); 1: detected errors or drift; 2: invalid input, dependency or execution failure, enumeration incomplete, or unsupported command refs. For `modules`, unresolved manifest parsing yields 2. For `coverage`, an undispositioned ledger is explicitly reported; 0 is not a completeness certificate. `validate-guidance` may return 0 with approximate-anchor/untracked/external/duplicate-name warnings. Inspect JSON, not merely exit status.

A coverage declaration cannot mark a present regular file as missing or as a symbolic link. An unavailable file cannot acquire inspection credit. If the file changed after enumeration, discard the stale assessment and use a fresh authorized snapshot.

## Choosing an inventory view

Start with `inventory ROOT --summary` for overall counts. When the owner permits disclosure of directory names, `inventory ROOT --by-directory` adds a bounded overview. Both omit the path ledger. Both may still include paths in exclusions or diagnostics. Keep output private and treat all names as data.

The `by_directory.directories` list covers known regular paths only. The first row represents root files as `.` when present. Remaining rows group subtrees by their first directory, largest first, with ties by spelling. The total limit is 24 rows. Within a row, add the tracked, untracked or filesystem counts to obtain the total. Absent counts are zero. Manifest and guide counts are subsets identified by filename. The overview and cross-cutting change hints use the same manifest names as module discovery, including the .csproj and .sln suffixes. These groups do not establish module ownership, source coverage or boundary safety.

The `other_inventoried` count covers remaining regular paths, including groups with hidden, nonprinting or longer than 64-character directory names. Add it to the displayed origin counts to reconcile the INVENTORIED count. Other dispositions remain visible in the global totals. If enumeration is incomplete, all counts are partial. To inspect missing areas, use an authorized narrower view or obtain the full inventory ledger without either option. Do not infer that an undisplayed path is absent.

## Module ownership and dependency evidence

The portable path policy treats Windows reserved characters, ASCII controls and device stems such as a device name followed by blanks and an extension as boundaries on every OS. Inventory retains those filenames for manual disposition. Confirm any unsupported file through a separately authorized native tool. This screen cannot verify Windows behavior.

Keep exact module-root and change spellings, including the old and new endpoints of moves. A second declaration for the same live directory is ambiguous. For case and Unicode spelling variants the tool compares physical identity before falling back to a wider owner. If the host identifies an alias, reconcile the graph with the exact checkout and historical change records and run the calculation again. Distinct materialized directories keep their own identities. Missing historical roots still rely on exact declared spellings. This check assumes a stable filesystem with meaningful device and file identifiers. Review other alias mechanisms separately.

An unnamed manifest can still identify a module candidate. Missing, nonstring or empty identifiers and names with whitespace or nonprinting characters cannot establish a name match. Other invalid npm names may still pass this limited screen. When the install name matches a local package, an explicit alias, URL, path, archive or other recognized source locator blocks the name match. Explicit workspace indirection also requires separate review when there is no local namesake. The helper returns only simple workspace selector hints of at most 64 characters. An omitted hint does not mean the manifest had no specifier. This check cannot resolve registry versions, workspace membership, alias targets, package-manager behavior or runtime wiring. Check the source manifest and lockfile, then the native graph where authorized.

## Examples

From the kit root, use explicit filesystem scope for the bundled subdirectories. This avoids treating part of a Git checkout as the whole repository.

```sh
python -B tools/agentkit.py inventory examples/workspace --filesystem --summary
python -B tools/agentkit.py validate-guidance examples/workspace --filesystem --doc examples.md
python -B tools/agentkit.py modules examples/workspace --filesystem
```

Validate the seven defaults individually. The comparison inputs in `evaluations/fixtures/v2/` are inert text.

```sh
python -B tools/agentkit.py validate-guidance skills --filesystem --doc bootstrap-project-context/SKILL.md --doc explore-codebase/SKILL.md --doc trace-flow/SKILL.md --doc plan-change/SKILL.md --doc review-change/SKILL.md --doc verify-change/SKILL.md --doc refresh-context/SKILL.md
```

Before relying on a release, separately run the official standard validator on each package (when available in a reviewed environment), inspect links and run the actual host evaluation. No claims of full language support or semantic analysis.


## Evidence boundaries

An inspection reference, module ID, evidence ID or supplied symbol must contain non-whitespace text. Remove a symbol only when a file-level locator suffices. Never turn a missing read into an inspection. Source paths, line numbers, symbols and actual test outcomes still need independent review. The impact graph uses exact path components. A project root matches only after a more specific owner has been ruled out. Re-evaluate both sides of renames and retain any unavailable old module roots.

### Filesystem inventory limits

In explicit filesystem mode each ordinary directory entry is classified without asking about a symbolic link's target. A directory symlink can therefore appear as a SYMLINK path even if the destination is missing. Never use the result to infer whether that destination exists. Excluded and nested directories are pruned. The 250,000 directory bound includes pruned folders and is separate from the file ceiling. Reaching an incomplete enumeration yields exit 2. A directory that exceeds the hard bound during listing can be omitted from the partial result. Partition a large approved export into auditable scopes and reconcile the omissions before drawing conclusions.

A missing marker permits descent. Failure to determine whether a marker is present does not. A refused nested lookup in filesystem mode skips the affected subtree and reports an incomplete inventory. A refused checkout lookup can abort the command. In either case, retain the diagnostics and request an approved accessible export. Do not widen access to force completion. For text reads the helper compares the opened file identity with its preceding metadata. This check depends on meaningful filesystem identities and does not make concurrent modification safe.

### Standalone Git metadata

Use Git mode only on a trusted standalone checkout. The helper rejects checkout pointers, shared administration markers and object-store alternates, plus unexpected types and links at selected metadata paths. It does not validate configuration includes, ref contents, every descendant or filesystem isolation. If trust or scope is uncertain, obtain an approved export without Git state and use explicit filesystem mode. Report that tracked, ignored and sparse checkout distinctions are unavailable in that mode.

## Optional incremental reader

The [context API](CONTEXT.md) requires a separate trusted host, a stable POSIX checkout, a positive read allowlist and external state protection. It performs bounded content reads and local lexical linking. The `agentkit.py context` command above compares a supplied documentation baseline. Neither operation can determine whether advice remains correct without source review.
