# Host-managed evidence

This optional Python API runs in a trusted reader outside the agent. Use an isolated, stationary, sanitized checkout on a tested POSIX filesystem. Every packet opens every approved file, even if it will be omitted. Grant only the paths necessary for this question. Do not use this reader on production, secret-bearing or concurrently mutable sources. Host controls and a separate authorization record are mandatory. The grant and constraint strings merely identify them.

## Try the synthetic example

From the verified complete package with the isolated runtime described in [installation](INSTALL.md), run the following here-document. The reader leaves the bundled example unchanged. Direct shell temporary files to an approved scratch area. In a restricted zsh environment set TMPPREFIX there as well as TMPDIR.

~~~sh
python -I -B - <<'PY'
from pathlib import Path
import sys
kit = Path.cwd()
sys.path.insert(0, str(kit / 'tools'))
from context_index import Session, encode
scope = dict(root=kit / 'examples/workspace',
             paths=['AGENTS.md', 'apps/cart/AGENTS.md', 'apps/cart/cart.mjs',
                    'packages/quantity/quantity.mjs', 'packages/quantity/limits.json'],
             workflow='trace-flow', grant='demo-only', constraints=['read-only'])
reader = Session(**scope)
packet = reader.packet(['quantity'], required=['apps/cart/cart.mjs'], budget=8192)
assert len(encode(packet)) <= 8192 and not packet['required_missing']
reader.remember('flow-1', 'evidence', ['apps/cart/cart.mjs'], critical=True)
archive, pin = reader.checkpoint(max_bytes=2048)
# Reconfirm scope and the separately retained pin before restoring.
resumed = Session(**scope, resume=(archive, pin))
next_packet = resumed.packet(['limits'], budget=8192)
assert next_packet['memory'][0]['state'] == 'CURRENT'
assert 'apps/cart/cart.mjs' in next_packet['evidence']
print(next_packet['coverage'])
PY
~~~

## Focused view

For a known answer start with permitted direct reads. Use `intake_view.Intake` for a bounded multi-file question. The example below runs from the complete toolkit root on the same synthetic files.

~~~sh
python -I -B - <<'PY'
from pathlib import Path
import sys
kit = Path.cwd()
sys.path.insert(0, str(kit / 'tools'))
from intake_view import Intake
paths = ['AGENTS.md', 'apps/cart/AGENTS.md', 'apps/cart/cart.mjs',
         'packages/quantity/quantity.mjs', 'packages/quantity/limits.json']
reader = Intake(kit / 'examples/workspace', paths, lambda: 'synthetic-read-1',
                workflow='trace-flow')
view = reader.prepare(['quantity'], required=['apps/cart/cart.mjs'])
print(view)
PY
~~~

- In a trusted host replace the demonstration callback with a current authorization check. Return an opaque grant ID bound to the owner, scope, restrictions, workflow, expiry and session. Raise on denial. Never accept a callback, authority, acknowledgement or checkpoint from an agent or project.
- Include applicable rules in the grant. Use `local_paths` to narrow a known path and its allowed parent rules. Specify one to six literal terms. Workflow defaults rank lexical evidence. Choose `map` for broad discovery or `reuse` to inspect candidates under an existing read grant. Include current required and changed paths explicitly. Supply retired names as terms. No Git diff is computed here.
- Read `coverage` and the excerpts. A local pass can add relevant tests, references or sibling definitions. Missing, unresolved, excerpted, deferred and omitted evidence still requires investigation. Required files and known governing rules must fit. Raise the authorized budget or use direct reads on failure. Encoded sizes include metadata. They say nothing about provider tokens.
- Only after successful delivery call `reader.delivered(view)` on the exact pending view. Each `prior` entry gives the first, last and total lines of a span available earlier in the same verified context. Use `recheck=True` when checking again. Discard receipts if previous content might no longer be visible. Neither delivery nor a search counts as a required direct read, semantic understanding or a passed test. A changed source or grant invalidates reuse. Reacquire evidence after interruptions.

## Use evidence conservatively

1. Set a canonical absolute root and a reviewed, case-unique list of relative paths. Assign a fresh grant identifier tied to the owner, root, rights, expiry and workflow. Deny hidden paths, dependencies outside scope, symlinks, hard links, nested checkouts, device crossings and untrusted configuration. Never merge state from different workspaces.
2. Request one to eight terms. Put mandatory evidence in `required`. Each result has a snapshot, constraints, source excerpts with first and total line numbers, links, omissions and missing requirements. Check `required_missing`, `coverage.unavailable`, `truncated` and `partial_parses`. Inspect `dependencies(path)` after a fresh packet. Edges are lexical hints for selected Python and JS/TS imports, mapped filenames and document links. Follow dynamic registration, generated clients, external consumers and ambiguous paths separately. Report uncertainty.
3. The index hashes fresh bytes and file modes, reuses unchanged parse hints and resolves links against the current set. Unchanged full files may be skipped within a session. Ask explicitly for a path needed again. A repeated directory layout can be grouped when it has no local match or linked priority. Read withheld paths separately if material. No match or omission proves absence.
4. Use `remember` only for approved IDs of requirements, risks, decisions or evidence and up to 16 fully delivered references. Keep the authoritative content outside the model. A changed snapshot makes earlier records stale. Revalidate before relying on them. Critical references are always requested again, even when stale. Any required gap blocks the dependent conclusion.
5. Retain checkpoint bytes in a private, scoped, append-only store outside the workspace. Pin their hash and sequence independently. Checkpoint data includes names, references and fingerprints. Treat it as sensitive. Enforce freshness, expiry, single-writer ownership and rollback prevention externally. Reauthorize after interruption, compare the last completed operation to the ledger and restore with the same scope only. Rebuild on scope or version change. Preserve older evidence and unresolved obligations. A matching digest alone cannot establish authority or recency.

## Limits and recovery

The current limits are 20,000 names, 128 KiB per source, 32 MiB admitted source bytes, 50,000 references, 64 memory records and 8 MiB checkpoint bytes. Host CPU, time and memory limits still apply. A packet budget is 512 to 100,000 encoded bytes. It does not bound provider context or total tokens. Checkpoint compaction can discard parse hints while retaining every memory record. On any exception or evidence mismatch discard the active reader, preserve the last verified evidence, and narrow the authorized task or explicitly revise the budget. Never omit mandatory sources just to fit. The library does not persist automatically or restore a provider conversation.
