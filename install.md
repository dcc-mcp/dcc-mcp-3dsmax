# Install dcc-mcp-3dsmax

<!-- install-sop-version: 1 -->

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dcc-buddy-3dsmax-icon-dark.svg">
  <img align="right" src="docs/assets/dcc-buddy-3dsmax-icon.svg" width="32" height="32" alt="">
</picture>

This is the authoritative install runbook for the 3ds Max adapter. It implements
[DCC-MCP Adapter Install SOP v1](https://dcc-mcp.github.io/dcc-mcp-core/guide/adapter-install-sop).
The agent-first CLI emits the shared Install SOP v1 JSON report and owns only
the adapter package, startup hook, and receipt. It does not change the shared
Core catalog. For the universal front door, use
`dccmcp install --dcc-type 3dsmax --json` and
`dccmcp install --dcc-type 3dsmax --execute --json` from the official
`dccmcp` CLI; this runbook documents the adapter-owned lifecycle that the
CLI's `read-install-instructions` next step points to.

## Requirements

- **Platforms:** Windows only. macOS and Linux are not supported because
  Autodesk 3ds Max is Windows-only.
- Autodesk 3ds Max 2017 or later with Python 3 and `pymxs`.
- The target `3dsmaxpy.exe` or embedded `Python\python.exe`. Do not substitute
  an arbitrary `python` on `PATH` for the embedded host interpreter; pass it
  explicitly with `--python` when discovery cannot select it.
- `dcc-mcp-core>=0.22.2,<0.23.0` and `dcc-mcp-server>=0.22.2,<0.23.0` as the
  packaged dependency range. The lifecycle CLI installs these through the
  adapter dependency set. Separately, the CLI and generated startup hook check
  the runtime compatibility range `>=0.22.2,<1.0.0` for Core and Server in the
  target interpreter before mutation, reporting `core_version_too_old`,
  `core_version_unsupported`, `server_version_too_old`, or
  `server_version_unsupported` before touching the host when the range is not
  satisfied.
- Permission to write the user's 3ds Max `userStartupScripts` directory and
  the user receipt directory.

Installing files is not proof that 3ds Max tools are callable. A directly
usable result requires a running host and a typed sidecar readiness probe.

## Supported versions

| Adapter | Packaged `dcc-mcp-core` | CLI/hook Core and Server compatibility | 3ds Max | Embedded Python | Platforms |
| --- | --- | --- | --- | --- | --- |
| `0.2.x` | `>=0.22.2,<0.23.0` | `>=0.22.2,<1.0.0` | 2022 | 3.7 (Python 3.7 compatibility payload) | Windows |
| `0.2.x` | `>=0.22.2,<0.23.0` | `>=0.22.2,<1.0.0` | 2023-2026 | 3.9+ | Windows |
| `0.2.x` | `>=0.22.2,<0.23.0` | `>=0.22.2,<1.0.0` | 2017-2021 | Python 3 with `pymxs` | Windows (best effort; verify on the target host) |

Unsupported host or Core/Server runtime versions fail preflight with exit `10`
before changing packages, hooks, or receipts. `--dcc-path` selects the exact
host version and its matching versioned `userStartupScripts` profile;
`--python` selects the exact target interpreter recorded in the plan and
receipt.

The repository tests lifecycle behavior without launching 3ds Max. A real
host is still required for final readiness and scene-tool validation.

## Agent quick path

Install the public package in the environment used to run the lifecycle CLI:

```powershell
python -m pip install --upgrade "dcc-mcp-3dsmax"
```

Plan first with `--dry-run`, then apply with `--yes`. `--json` writes exactly one
Install SOP v1 object (`schema_version: 1`) to stdout; diagnostics go to stderr.
Both commands accept the uniform flags `--json`, `--yes`, `--dry-run`,
`--dcc-path <path>`, and `--python <path>` for every verb.

```powershell
dcc-mcp-3dsmax install --json --dry-run `
  --dcc-path "C:\Program Files\Autodesk\3ds Max 2025" `
  --python "C:\Program Files\Autodesk\3ds Max 2025\Python\python.exe"

dcc-mcp-3dsmax install --json --yes `
  --dcc-path "C:\Program Files\Autodesk\3ds Max 2025" `
  --python "C:\Program Files\Autodesk\3ds Max 2025\Python\python.exe"
```

`--dry-run` executes the same read-only host, interpreter, installed-Core,
partial-state, and receipt-ownership preflight as the mutation path, then emits
executable `next_steps[]` without installing a package, hook, or receipt.
Inspect `dcc_type`, `host`, `python`, `adapter_version`, `core_version`,
`install_state`, `steps[]`, `receipt_path`, `verify`, and every
`next_steps[]` entry before executing. `status` and `verify` are read-only;
`--dry-run` requests a plan, while `--yes` authorizes mutation. Without either
flag, `install`, `upgrade`, and `uninstall` (when a valid receipt exists)
return exit `10` with `confirmation_required`. `--json` never opens an
interactive prompt.

The standard exit codes are:

| Code | Meaning |
| ---: | --- |
| 0 | Completed or planned successfully |
| 10 | Preflight, ownership, or receipt failure |
| 20 | Package acquisition failure |
| 30 | Transactional install or uninstall failure |
| 40 | Standalone `verify` did not reach usable |
| 50 | `requires_restart` — post-commit verification was deferred, or a loaded/locked artifact requires restart before retrying |

Exit `10` covers ambiguous receipt/hook ownership on every verb:
`receipt_missing`, `receipt_invalid`, `receipt_ownership_invalid`, and
`startup_hook_missing_or_modified`. Exit `30` covers a `partial` state
encountered by `uninstall`; `install` and `upgrade` also return exit `10` for a
`partial` state with an existing receipt. Exit `40` means standalone `verify`
could not reach `directly_usable=true`, including receipt and hook ownership
failures observed during verification. After `install --yes` or `upgrade --yes`
commits, any unsuccessful verification (including a closed host or a `missing`
probe) returns `requires_restart` and exit `50` without requiring Windows file
lock evidence; exit `50` also covers actual Windows lock and deferred-cleanup
evidence reported by other verbs.

The CLI accepts `install`, `status`, `verify`, `uninstall`, and `upgrade`.
Use `--startup-dir` only for a non-standard profile and `--receipt-path` only
for an explicitly managed receipt location. `--source local` is a development
override for repository checkouts; normal installs use `--source pypi`.

## Manual path

The release MZP remains the 3ds Max drag-and-drop host path. Download the
immutable `dcc-mcp-3dsmax-<version>-win64.mzp` release asset and drag it into
the 3ds Max viewport. See [MZP runbook](packaging/README.txt) for the full
control-file behavior. The installer stages a versioned payload under
`<user scripts>/dcc_mcp_3dsmax/versions/<version-id>`, switches `current.txt`
only after staging succeeds, installs the startup hook, wraps startup with
`capture_bootstrap_errors`, uses `dcc_mcp_core.install_lifecycle.safe_remove_tree`
for guarded cleanup, and defers locked cleanup to the next 3ds Max startup via
an out-of-tree uninstall marker. Restart 3ds Max once after the drag-and-drop
install so the startup hook activates the new version.

The MZP and lifecycle CLI are separate ownership domains. Do not use a CLI
receipt to remove an MZP payload, and do not apply an MZP over a CLI-owned
receipt without first uninstalling through the CLI. For repository development
only, the legacy setup helper remains available:

```powershell
python skills/dcc-mcp-3dsmax-setup/scripts/setup_dcc_mcp_3dsmax.py --source local
```

For a non-standard profile, pass `--startup-dir`; for a managed receipt
location, pass `--receipt-path`. These paths are recorded in the plan and
receipt and must be passed consistently to `verify`, `upgrade`, and `uninstall`.

## Verify

After installation, close and reopen 3ds Max so the startup hook can run, then
verify from a shell:

```powershell
dcc-mcp-3dsmax status --json --dcc-path "C:\Program Files\Autodesk\3ds Max 2025" --python "C:\Program Files\Autodesk\3ds Max 2025\Python\python.exe"
dcc-mcp-3dsmax verify --json --dcc-path "C:\Program Files\Autodesk\3ds Max 2025" --python "C:\Program Files\Autodesk\3ds Max 2025\Python\python.exe"
```

`install --yes` and `upgrade --yes` chain the same verification automatically.
Verification checks receipt ownership, independent regular-file identity, and
digests; symlink, reparse-point, and hardlink aliases fail closed even when the
bytes match. The receipt persists both its own file identity and the installed
hook identity, so replacing either with an independent same-bytes file also
fails closed. New Windows ownership records use the versioned
`windows-file-id-v1` scheme with the full native volume and 128-bit file ID,
not Python's version-dependent `st_dev`. Receipt, hook, previous-hook and
transaction identities can therefore be checked across Python versions.
Untagged legacy Windows records remain fail closed; they are not rewritten or
matched by truncating the device ID. Keep the original adapter and lifecycle
interpreter available for receipted uninstall before a fresh installation.
Preserve unresolved legacy transaction journals for recovery with that original
runtime; do not remove them manually.

Verification imports the exact adapter and Core versions in the selected
interpreter, checks bootstrap-error records, and waits for the typed
`3dsmax-animation__get_time_settings` sidecar probe via Core's
`wait_for_sidecar_ready`. This bundled read-only query runs through host
dispatch without changing the timeline or requiring the animation skill to
have been loaded first. Only `verify.directly_usable=true` with
`failure_stage: null` and `failure_reason: null` proves the runtime is callable.
A copied hook or a live process alone is insufficient. Invalid or failed
readiness results are reported with bounded reason identities; probe exception
text and values are never copied into the public report. If Core exhausts its
polling budget, `probe_failed` is preserved for a failing tool and `missing`
for an unregistered host; a host that is still booting reports `timeout`. Core
still owns retry policy, so a permanent unknown-tool error may consume the
timeout budget.

No automated test in this repository claims to have opened a real 3ds Max
instance. Run the generated smoke prompt only after the operator starts the
licensed host. For the shared gateway path, follow `dccmcp verify` and
`dccmcp wait-ready --instance-id` as described in [README.md](README.md).

## Upgrade

Plan and apply upgrades through the same receipt-owned transaction:

```powershell
dcc-mcp-3dsmax upgrade --json --dry-run --dcc-path "C:\Program Files\Autodesk\3ds Max 2025" --python "C:\Program Files\Autodesk\3ds Max 2025\Python\python.exe"
dcc-mcp-3dsmax upgrade --json --yes --dcc-path "C:\Program Files\Autodesk\3ds Max 2025" --python "C:\Program Files\Autodesk\3ds Max 2025\Python\python.exe"
```

The selected host, target Python, and any already-installed Core are checked
before pip, hook, or receipt mutation. The hook and receipt are staged before
commit. Before pip runs, the CLI records the exact frozen package provenance
and dependency state. A receipt owned by a different startup hook fails closed
and cannot supply `previous_hook` state for the selected target; the preserved
hook state records the identity from which it was captured. If commit fails,
it restores the previous files and reads
back their exact presence, bytes, digests, and independent file identity. A
symlink, reparse point, hardlink alias, or same-bytes identity swap fails
closed. The CLI always attempts to reconcile the complete package snapshot and
verify its digest. Any file or package mismatch returns
`transaction_rollback_incomplete`; it is never reported as a successful
recovery. A Windows file lock returns exit `50` with a
restart-and-verify next step instead of deleting the live installation.

## Uninstall

Preview and then consume the owned receipt:

```powershell
dcc-mcp-3dsmax uninstall --json --dry-run --dcc-path "C:\Program Files\Autodesk\3ds Max 2025" --python "C:\Program Files\Autodesk\3ds Max 2025\Python\python.exe"
dcc-mcp-3dsmax uninstall --json --yes --dcc-path "C:\Program Files\Autodesk\3ds Max 2025" --python "C:\Program Files\Autodesk\3ds Max 2025\Python\python.exe"
```

Uninstall verifies the recorded path and digest, restores any startup hook
that existed before the first receipted install, removes the target package,
and consumes the receipt. It is idempotent and reports the already-absent state
only when both the receipt and the startup hook are absent. If a previous hook
was restored and the receipt was consumed, a subsequent uninstall returns exit
`10` with `receipt_missing` because the restored hook is unreceipted; do not
delete that hook to satisfy a repeated-uninstall check. Uninstall refuses to
delete an unreceipted or modified hook.

Use the MZP dialog's Uninstall action for MZP-owned payloads. Its existing
out-of-tree uninstall marker completes locked cleanup on the next 3ds Max
startup.

## Troubleshooting

| Result | Diagnosis | Action |
| --- | --- | --- |
| Exit `10`, `host_not_found`, `python_not_found`, or `startup_dir_not_found` | Host, embedded interpreter, or versioned profile could not be resolved | Pass the exact `--dcc-path`, `--python`, and, for a custom profile, `--startup-dir`. Selected paths are recorded in the plan and receipt. |
| Exit `10`, `core_version_too_old`, `core_version_unsupported`, `server_version_too_old`, or `server_version_unsupported` | Target interpreter does not satisfy the CLI/hook compatibility range `>=0.22.2,<1.0.0` for Core and Server | Upgrade `dcc-mcp-3dsmax` in the selected target interpreter. Do not claim the host is usable until verification sees Core and Server 0.22.2 or newer. |
| Exit `10`, `package_ownership_locked` | Another lifecycle operation holds the package mutex | Wait for it to finish, then rerun `status --json` and the same command. |
| Exit `20`, package acquisition failure | Pinned adapter wheel could not be verified or acquired | Re-acquire only from the official source and rerun the plan. |
| Exit `30`, `package_rollback_incomplete` or `transaction_rollback_incomplete` | Previous package provenance, dependency set, hook, or receipt could not be verified after recovery | Stop further lifecycle mutations and preserve the one-object JSON report. Transaction rollback attempts both file restoration and package reconciliation; matching bytes alone do not prove independent ownership. Repair the selected interpreter from a trusted exact artifact or environment lock, then run `status --json` and `verify --json`. |
| Exit `10`, `receipt_missing`, `receipt_invalid`, `receipt_ownership_invalid`, or `startup_hook_missing_or_modified` | Ambiguous or tampered ownership during preflight or receipt checks | Do not delete files manually. Run `status --json`, preserve the report, and use a receipted repair. Uninstall fails closed when ownership is ambiguous. |
| Exit `30`, `startup_hook_missing_or_modified` | `uninstall` encountered a `partial` installation state caused by an unreceipted or modified hook | Do not delete files manually. Run `status --json` and preserve the report, then repair with `install --yes` before retrying uninstall. Receipt failures during `uninstall` return exit `10` instead. |
| Exit `40`, `receipt_missing`, `receipt_invalid`, or `startup_hook_missing_or_modified` | `verify` found ambiguous or tampered ownership | Do not delete files manually. Run `status --json`, preserve the report, and use a receipted repair before verifying again. |
| Exit `40`, `bootstrap_error`, `bootstrap_log_unavailable`, or readiness failure | Startup hook failed or sidecar probe did not become usable | Inspect the bounded bootstrap-error directory named in the receipt and the gateway/sidecar diagnostics. Confirm the host is open and the startup hook ran. |
| Exit `50`, `requires_restart` | Post-commit verification after `install --yes` or `upgrade --yes` did not reach `directly_usable=true` (for example, the host is closed or the sidecar probe is `missing`), with no file lock required | Start or restart 3ds Max so the startup hook runs, then run the emitted `verify` command. |
| Exit `50`, `windows_file_lock` | A loaded native file prevents safe replacement or removal | Close every 3ds Max process using the payload, restart 3ds Max if the report requests it, and run the emitted verify command. Do not delete loaded native files or the receipt by hand. |

Bootstrap diagnostics are written by `capture_bootstrap_errors` in the bounded
bootstrap-error directory named in the receipt and include timestamp, stage,
error class, and message. Logging failures remain visible alongside the
original startup error. The public MCP URL remains `http://127.0.0.1:9765/mcp`;
the per-instance port is intentionally ephemeral.

For shared runtime diagnosis, preserve the failed result and run:

```powershell
dccmcp doctor
dccmcp list
```

The currently published `0.2.22` catalog `instructions_url` points at the
`0.2.22` release commit below; that published file still contains the pre-SOP
runbook. The catalog URL is updated by the catalog release process after this
runbook is merged and released:

```text
https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-3dsmax/c42d5678af3ec54689b5c6d32c33b31498d5425f/install.md
```
