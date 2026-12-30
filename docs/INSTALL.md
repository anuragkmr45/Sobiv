# Install Sobiv locally

Use an authorized, disposable project on a trusted workstation. Stop the client during file changes. Keep the toolkit and backups outside the target and any skill search path. Never point the installer at a home directory, a global configuration directory or a live checkout.

## What you need

- **To read a skill**, a Markdown viewer and the complete folder. There is no runtime dependency.
- **For the installer**, a verified complete kit or source checkout and CPython. Local checks cover 3.12.12 and 3.14.2 on macOS 26.5.2, Apple Silicon. The `-ISB` flags isolate the interpreter, skip site packages and suppress bytecode. Use `python3` from the reviewed installation.
- **For explicit discovery**, Codex CLI 0.178.0 and 0.180.0 each listed the expected one and seven skills with process-level registration. After GitHub installation, isolated Codex 0.180.0 catalog checks also found all seven in a plain project and a trusted test checkout without extra registration. Agent behavior, other platforms and default automatic selection remain unqualified.
- **For the optional cart test**, Node.js 24.12.0 was tested. The sample declares Node.js 20 or later. Git 2.50.1 was used for source checks.

## Obtain and verify the kit

The upstream repository is [anuragkmr45/Sobiv](https://github.com/anuragkmr45/Sobiv). Use a trusted local copy if the reviewed commit is unavailable. These instructions assume a clean, stationary, user-owned copy. Do not install dependencies or run code from the project being inspected.

**Source checkout.** From the repository root check `git rev-parse HEAD` against the full commit ID supplied through a trusted channel. Check `git status --short --untracked-files=all` and `git ls-files --others --ignored --exclude-standard`. Investigate any unexpected files, links, submodules, filters or modifications before using the tools.

**Archives.** Choose `Sobiv-v3.0.0-rc9.zip` for everything or `Sobiv-v3.0.0-rc9-skills-only.zip` for Markdown alone. Obtain the exact approved SHA-256 separately. On macOS, for example, run

```sh
shasum -a 256 Sobiv-v3.0.0-rc9.zip
unzip -tq Sobiv-v3.0.0-rc9.zip
```

Match the first result exactly. Inspect names, sizes and types before extraction. Reject duplicate or case-ambiguous members, escaping or absolute paths, links, devices, unexpected content and unreasonable sizes. Extract the verified archive with a trusted tool into an empty private directory. From inside its single top-level folder run

```sh
shasum -a 256 -c SHA256SUMS
```

Check exact membership as well. The full kit lists its files in [the source allowlist](../governance/source-files.txt). The portable kit has seven skill folders containing eleven files. Both kits include [LICENSE](../LICENSE) and `SHA256SUMS` at the archive root. Keep the notice with your copy and include it when redistributing individual skills. The full kit includes the [registry](../governance/registry.json). An embedded manifest checks consistency. It cannot establish publisher identity.

## Install one skill or all seven

Start in the verified source or full kit root. The sample uses an existing, approved temporary directory designated by TMPDIR and resolves macOS path aliases. Keep it outside the kit and all discovery roots. For an existing authorized scratch project, set `PROJECT` to its physical absolute path after inspecting the project, applicable guides and ancestor catalogs. Never reuse a project with an active parent copy of the same skill.

```sh
PROJECT=$(mktemp -d "${TMPDIR:?}/sobiv.XXXXXXXX") && PROJECT=$(cd "$PROJECT" && pwd -P) || exit 1
printf 'Project  %s\n' "$PROJECT"
```

Choose **one** of the following on an empty destination. To install a single skill with its linked resources, run

```sh
python3 -ISB tools/install.py "$PROJECT" --skill explore-codebase
python3 -ISB tools/install.py "$PROJECT" --skill explore-codebase --check
```

For a separate project with all seven defaults, run

```sh
python3 -ISB tools/install.py "$PROJECT" --all
python3 -ISB tools/install.py "$PROJECT" --all --check
```

The installer uses the pinned registry, validates selected source files and creates only missing directories and new files beneath `.agents/skills/`. It refuses occupied names, merged upgrades and linked destinations. It does not start Codex or change your Git index or global settings. Unrelated skills stay in place. `--check` verifies only the selected names and their resources. Keep a record outside discovery of the project, selected names, release, trusted digest and any prior state.

**Portable archive.** In a clean, user-owned scratch project with checked ancestors and no `.agents` directory, run the following from the verified portable root. This stages one complete folder including `references/discovery.md`. It deliberately stops if the parent already exists.

```sh
(
  set -eu
  : "${PROJECT:?Set PROJECT to the verified scratch directory}"
  mkdir -m 700 "$PROJECT/.agents"
  mkdir -m 700 "$PROJECT/.agents/skills"
  cp -R skills/explore-codebase "$PROJECT/.agents/skills/"
  diff -r skills/explore-codebase "$PROJECT/.agents/skills/explore-codebase"
)
```

For all seven in another clean project, create only `.agents`, then copy the verified `skills` directory as `.agents/skills` and compare it recursively. Do not install the toolkit root, evaluation fixtures, example guides or preview.

## Check discovery

Check these four outcomes separately.

1. **Installed.** Run `--check` and compare selected paths with the [registry](../governance/registry.json). The single-skill example must include `.agents/skills/explore-codebase/SKILL.md` and its sibling `references/discovery.md`.
2. **Discovered.** Open a fresh isolated client at the project root. Inspect its active skill list, paths and descriptions. For an otherwise empty catalog, expect the one selected name or exactly [these seven](../README.md#choose-a-skill). Stop on duplicates, mismatched versions, missing files or unexplained extra entries.
3. **Explicitly invoked.** An example request in an authorized session is `$explore-codebase Map the quantity validator and its consumers. Read only.` Verify the actual selected procedure and evidence. Installation and discovery checks never submit this request.
4. **Automatically activated.** An ordinary request without a name tests selection separately. A listed folder or body read alone cannot prove correct application. Automatic routing is unverified.

### Explicit registration for Codex hosts

For explicit registration use the [Codex app-server protocol](https://learn.chatgpt.com/docs/app-server) with a **dedicated process** and empty private configuration. A consumer of this protocol can repeat the catalog check without a prompt or account. A regular interactive client may expose a different catalog. An earlier default prompt-rendering check exposed zero skills. Catalog results alone do not establish prompt contents.

Start an isolated, unauthenticated `codex --no-daemon app-server --stdio --strict-config` with network, unrelated roots, bundled skills, plugins and persistence disabled or isolated by the trusted host. Use a disposable home and state directory. Never start it against your normal settings for this check. Send one JSON message per line, waiting for each response before the next request. Replace `/absolute/project` with the same physical path in both requests, using a JSON encoder.

```jsonl
{"id":1,"method":"initialize","params":{"clientInfo":{"name":"sobiv_catalog","version":"1.0.0"},"capabilities":{"experimentalApi":true}}}
{"method":"initialized"}
{"id":2,"method":"skills/extraRoots/set","params":{"extraRoots":["/absolute/project/.agents/skills"]}}
{"id":3,"method":"skills/list","params":{"cwds":["/absolute/project"],"forceReload":true}}
```

The set operation replaces this process's extra roots. Check `result.data` for the single requested working directory, no errors and the exact enabled paths. Entries may be reported with user scope because the host registered an extra root. Check each path and digest. Close stdin and wait for exit. These messages never start a thread or turn. Closing the process discards the registration. Consult the [host validation guide](HOST-VALIDATION.md) before broader claims.

## Upgrade, remove and roll back

Disable the client and optional helpers first. Confirm which folders you installed using your external record. A matching name or checksum by itself does not prove ownership. Stop on any local edit, additional file, alias, changed permissions or concurrent update. Use a new, private, empty backup directory outside all discovery roots on the same filesystem.

**Remove or park a verified copy.** From the exact kit used for that install, select only the names you installed. This example parks one folder, without deletion. For seven use all seven registry names after `set --`. Keep the printed location.

```sh
: "${PROJECT:?Set PROJECT to the recorded project}"
BACKUP=$(mktemp -d "$(dirname "$PROJECT")/sobiv-backup.XXXXXXXX") || exit 1
printf 'Backup  %s\n' "$BACKUP"
(
  set -eu
  set -- explore-codebase
  for name do
    python3 -ISB tools/install.py "$PROJECT" --skill "$name" --check
  done
  for name do
    src="$PROJECT/.agents/skills/$name"
    test ! -e "$BACKUP/$name" && test ! -L "$BACKUP/$name" || exit 1
    mv -n "$src" "$BACKUP/$name"
    test ! -e "$src"
    diff -r "skills/$name" "$BACKUP/$name"
  done
)
```

Leave other skills, `AGENTS.md`, local changes and the parent directories alone. On uninstall, restart with no temporary registration and confirm the selected names disappeared.

**Upgrade.** Verify and stage the new version separately first. Park the old set using its own trusted kit. For an older release without this script, compare every managed directory and mode against its approved original before moving anything. Never merge versions. Install from the new verified kit, recheck its digests and catalog and discard stale context receipts. A prior release needs separate approval for continued use.

**Rollback.** Park the current unchanged candidate separately. Restore only the original verified backup into vacant paths. Use the same names as above and the original kit for verification. Inspect the backup for links, changed modes or new files before comparing content. The single-folder example assumes the recorded backup and project paths are still correct.

```sh
(
  set -eu
  : "${PROJECT:?Set PROJECT}" "${BACKUP:?Set BACKUP to the original backup}"
  name=explore-codebase
  dest="$PROJECT/.agents/skills/$name"
  test ! -e "$dest" && test ! -L "$dest" || exit 1
  test -d "$BACKUP/$name" && test ! -L "$BACKUP/$name" || exit 1
  diff -r "skills/$name" "$BACKUP/$name"
  mv -n "$BACKUP/$name" "$dest"
  python3 -ISB tools/install.py "$PROJECT" --skill "$name" --check
)
```

If interrupted, stay disabled. Compare the recorded names and trusted digests with the installed and parked trees before moving anything. Preserve partial copies, unknown files and all owner edits. Recover an intact approved version or leave it disabled. No project reset, stash or broad cleanup is needed.

## Optional helpers

Use an approved, isolated CPython environment for [static checks](TOOL-GUIDE.md), [context utilities](CONTEXT.md) and tests. Match [requirements](../requirements.txt) and the platform-specific [3.12](../governance/locks/runtime312.txt) or [3.14](../governance/locks/runtime314.txt) hashes. Supply independently verified wheels and installer. With a trusted, empty 3.14 environment on the tested platform and an approved local wheel directory, the offline preparation commands are

```sh
python -I -m pip install --no-index --find-links "$APPROVED_WHEELS" --only-binary=:all: --no-deps --require-hashes -r governance/locks/runtime314.txt
python -I -m pip check
```

Use the matching lock for 3.12. Never run a missing setup step without authority. Keep the [official validator](HOST-VALIDATION.md) isolated. No Python packages are needed by the standalone skills or staging tool.

## Skills CLI

### Install from GitHub

Use a clean, authorized scratch project with an empty catalog and isolated profile. Review the source, the CLI and your network policy first. `npx` may fetch and execute a package. The command contacts external services and the CLI may send installation telemetry. To opt out, set `DISABLE_TELEMETRY=1` and `DO_NOT_TRACK=1` before running it. For no network access use the [checked installer](#install-one-skill-or-all-seven).

```sh
npx skills add anuragkmr45/Sobiv
```

Choose all seven [Sobiv skills](../README.md#choose-a-skill), Codex and project scope. Decline unrelated additions. Stop if names, destinations or permissions differ. Avoid `--all`, which can select additional agents. **The CLI can overwrite existing folders, including untracked changes.** The example cart and toolkit utilities require the full source.

We verified the interactive command and a separate Codex-only copy on macOS 26.5.2, Apple Silicon, with Skills CLI 1.13.0, Node.js 24.12.0, npm 11.6.2 and Git 2.50.1. Both matched the seven folders and eleven skill files at [the checked commit](https://github.com/anuragkmr45/Sobiv/commit/62ee70bb6bd3286a80c136b35e388dfd049db853). The shorthand follows a moving source and CLI. Inspect `skills-lock.json`, compare the installed files against your reviewed revision and [check discovery](#check-discovery). A named upgrade to a different release remains unverified.

On 30 December 2026, we found all seven skills in the [Sobiv directory on skills.sh](https://www.skills.sh/anuragkmr45/sobiv) and separately confirmed each name in search under `anuragkmr45/sobiv`. Search results can change. You can install by repository name regardless of ranking. Keep your telemetry preferences and avoid repeated installs to influence the index.

### Use a cached CLI and local source

We checked Skills CLI 1.12.2 using Node.js 24.12.0 and npm 11.6.2 on macOS. Use a reviewed, cached CLI, a trusted local source with exactly seven entries and an isolated, empty project and profile. A normal `npx` invocation can fetch and execute packages. These examples require a prefilled cache and opt out of telemetry. Respect existing security and configuration policies. Do not bypass audit failures.

Start at the clean kit root. Inspect the output of the first command before installing. Expect exactly the seven [default names](../README.md#choose-a-skill).

```sh
SOBIV=$(pwd -P)
export DISABLE_TELEMETRY=1 DO_NOT_TRACK=1
npx --offline --yes skills@1.12.2 add "$SOBIV" --list -a codex
```

Use a **new** disposable project as above. The following guard deliberately refuses an existing lock, catalog or link. The two `yes` flags apply separately to npm and the CLI. Only use noninteractive add after reviewing the source, defaults and target. Select just one skill by substituting `explore-codebase` for `'*'` and use the matching installer check.

```sh
(
  set -eu
  cd "${PROJECT:?Set PROJECT first}"
  test ! -e skills-lock.json
  test ! -L skills-lock.json
  mkdir -m 700 .agents
  npx --offline --yes skills@1.12.2 add "$SOBIV" -a codex --copy --no-gitignore --skill '*' -y
  npx --offline --yes skills@1.12.2 list -p -a codex --json
  python3 -ISB "$SOBIV/tools/install.py" "$PROJECT" --all --check
)
```

Check project scope, source, paths, all eleven files and lock status. Local locks may include a personal absolute path. Keep them private. Global `-g` was exercised only with one skill in a disposable home. It writes outside the project and can affect other repositories. Leave it off. A local-source `update -p` returned an empty result and made no change.

**Removal and updates.** Stop clients. Back up the lock and managed folders outside discovery. Compare with the original kit and check that every selected entry is still tracked, unchanged and yours to remove. For a seven-skill test in the same disposable project, run the following after those checks.

```sh
(
  set -eu
  cd "${PROJECT:?Set PROJECT first}"
  python3 -ISB "${SOBIV:?Set SOBIV first}/tools/install.py" "$PROJECT" --all --check
  npx --offline --yes skills@1.12.2 remove bootstrap-project-context explore-codebase trace-flow plan-change review-change verify-change refresh-context -a codex -y --json
)
```

For a single-skill install, select only that skill for both operations. Inspect the result. Unrelated entries and parents should remain. Stage an upgrade in a separate project and compare the new source and lock. For rollback restore only verified owned entries into empty destinations, using the original source. Never replace a shared lock over unrelated changes. Keep ambiguous states disabled.

## Troubleshooting

| Symptom | Next check |
| --- | --- |
| Installer refuses the root | Resolve trusted temporary parents with `pwd -P`. Keep the project outside the kit. Inspect links and nested Git boundaries. |
| Existing or changed skill | Compare to the original source, preserve edits and resolve ownership. Avoid an overlay copy. |
| No skills or duplicates | Check project root, parent, global and explicit roots, version and enabled settings. Restart with one discovery path. Do not grant wider access. |
| Missing resource | Compare the entire selected folder with the original release. A lone `SKILL.md` may be incomplete. |
| Helper rejects an example subdirectory | Use `--filesystem` for an explicitly scoped file tree. For Git metadata use the exact authorized checkout root. |
| Missing, skipped or stale tests | Report the affected criterion as blocked or unverified and preserve any actual failures. |

See [operations](OPERATIONS.md) for recovery, revocation and incident handling.
