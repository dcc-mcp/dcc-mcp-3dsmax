# DCC Buddy for 3ds Max

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dcc-buddy-3dsmax-dark.svg">
    <img src="docs/assets/dcc-mcp-3dsmax.svg" alt="DCC Buddy for 3ds Max" width="600">
  </picture>
</p>

3ds Max plugin for the DCC Model Context Protocol (MCP) ecosystem.

<!-- dcc-mcp-coverage-pointer:start -->
<!-- Generated from dcc-mcp-catalog.yml by scripts/generate_adapter_pointer.py in dcc-mcp/dcc-mcp-core. Do not edit by hand. -->
## Part of the DCC Buddy host matrix

**dcc-mcp-3dsmax** — Core 3ds Max adapter for DCC Buddy — 3ds Max plugin with host-side
bridge and sidecar support.

It is one of **49 host adapters** in the DCC Buddy catalog. Every adapter speaks the
same MCP protocol and builds on the same core runtime contract; each one exposes the
tools its own host needs on top of that.

- [All host adapters and install metadata](https://dcc-mcp.github.io/ecosystem)
- [Host matrix on the core README](https://github.com/dcc-mcp/dcc-mcp-core#readme)
- [Showcase](https://dcc-mcp.github.io/showcase)

This block is generated from the catalog entry in
[`dcc-mcp-catalog.yml`](https://github.com/dcc-mcp/dcc-mcp-core/blob/main/dcc-mcp-catalog.yml).
Re-run the generator after changing the catalog.
<!-- dcc-mcp-coverage-pointer:end -->

## Features

- **Sidecar MCP Server**: Starts `dcc-mcp-server.exe sidecar` and keeps 3ds Max scene edits on the main thread
- **Progressive Skill Loading**: Discover skills without loading them immediately
- **Verified Undo/Redo**: `3dsmax-undo` reverses host operations and confirms each step, and every destructive tool declares whether it is undoable — see `docs/UNDO.md`
- **Shared Gateway**: Registers with the stable gateway at `http://127.0.0.1:9765/mcp`
- **Job Persistence**: SQLite-based job storage for long-running operations
- **Prometheus Metrics**: Optional `/metrics` endpoint for monitoring

## Agent workflow

Choose the connection path that matches your client:

- **Shell or headless agent:** use the standard `dccmcp` CLI through the shared gateway.
- **IDE MCP client:** connect to `http://127.0.0.1:9765/mcp`.
- **3ds Max setup:** follow [`install.md`](install.md) to install the runtime
  and startup hook.

Prefer typed skills and tools over raw scripts.

## Installation

The standard path is the official `dccmcp` CLI from
[`dcc-mcp/dcc-mcp-cli`](https://github.com/dcc-mcp/dcc-mcp-cli). Install the CLI,
then let it discover your 3ds Max installation, build an adapter install plan,
and verify the adapter. `dcc-mcp-cli` remains a compatibility alias for existing
automation. This adapter requires `dcc-mcp-core>=0.22.2` and
`dcc-mcp-server>=0.22.2`; pair that Core baseline with the `dccmcp` 0.23.x
release line. Installing Core itself does not provide the `dccmcp` command.

The CLI install feed and the published adapter may still offer an older release
that resolves a Core below this baseline. Always check the plan before
executing it; do not install an adapter whose declared Core requirement is
below `0.22.2`.

### Install the standard CLI

If `dccmcp` is missing, obtain user consent before installing the official
release. Prefer the package manager or PyPI channel:

```powershell
# Windows (WinGet; provides `dccmcp`)
winget install --id DccMcp.DccMcpCli --exact

# Or install the Python distribution into your active environment
python -m pip install --upgrade dcc-mcp-cli
```

On macOS use `brew tap dcc-mcp/tap && brew install dccmcp`. The standalone
installer is also available when a package manager is not preferred:

```bash
# Linux/macOS
curl -fL https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-cli/main/scripts/install-cli.sh -o install-cli.sh
cat install-cli.sh
sh ./install-cli.sh

# Windows PowerShell
Invoke-WebRequest https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-cli/main/scripts/install-cli.ps1 -OutFile .\install-cli.ps1
Get-Content -Raw .\install-cli.ps1
& .\install-cli.ps1
```

Confirm the install and check for updates:

```bash
dccmcp --version
dccmcp update          # normal self-update
dccmcp update check    # read-only check
dccmcp update apply    # explicitly stage the next launch
```

`update apply` stages the CLI only. It does not update a running
`dcc-mcp-server`; update that server in its own environment.

### Install and verify the adapter with `dccmcp`

Discover the installed hosts first, then build an auditable plan and execute
it after consent. Pass the same explicit host directory and interpreter to
every step so multiple installed 3ds Max versions cannot be confused:

```powershell
$dccPath = "C:\Program Files\Autodesk\3ds Max 2025"
$pythonExe = "C:\Program Files\Autodesk\3ds Max 2025\3dsmaxpy.exe"
$coreFloor = [version]'0.22.2'

# The specifier must be satisfiable AND must not admit a Core below the
# floor. Reject contradictory ranges such as >=0.22.3,==0.22.2 and malformed
# clauses; a high min_core_version alone does not prove the range is safe.
function Test-CoreBaseline($adapter, [version]$floor) {
    if (-not $adapter.min_core_version) { return $false }
    if ([version]$adapter.min_core_version -lt $floor) { return $false }
    $clauses = @()
    foreach ($part in ([string]$adapter.core_requirement -split ',')) {
        if ($part -match '^\s*(>=|<=|==|!=|>|<)\s*(\d+(\.\d+){1,3})\s*$') {
            $clauses += @{ op = $Matches[1]; ver = [version]$Matches[2] }
        } else { return $false }
    }
    if ($clauses.Count -eq 0) { return $false }
    function Next-Version([version]$v) {
        $b = $(if ($v.Build -ge 0) { $v.Build } else { 0 })
        $r = $(if ($v.Revision -ge 0) { $v.Revision } else { 0 })
        if ($r -gt 0) { return [version]"$($v.Major).$($v.Minor).$b.$($r+1)" }
        if ($b -gt 0) { return [version]"$($v.Major).$($v.Minor).$($b+1)" }
        return [version]"$($v.Major).$($v.Minor+1).0"
    }
    function Prev-Version([version]$v) {
        $b = $(if ($v.Build -ge 0) { $v.Build } else { 0 })
        $r = $(if ($v.Revision -ge 0) { $v.Revision } else { 0 })
        if ($r -gt 0) { return [version]"$($v.Major).$($v.Minor).$b.$($r-1)" }
        if ($b -gt 0) { return [version]"$($v.Major).$($v.Minor).$($b-1)" }
        if ($v.Minor -gt 0) { return [version]"$($v.Major).$($v.Minor-1).9999" }
        return [version]'0.0.0'
    }
    $candidates = @($floor, (Prev-Version $floor), (Next-Version $floor))
    foreach ($c in $clauses) { $candidates += $c.ver; $candidates += (Next-Version $c.ver); $candidates += (Prev-Version $c.ver) }
    $admitsFloorOrHigher = $false
    foreach ($cand in ($candidates | Sort-Object -Unique)) {
        $ok = $true
        foreach ($clause in $clauses) {
            $pass = switch ($clause.op) {
                '>=' { $cand -ge $clause.ver }
                '>'  { $cand -gt $clause.ver }
                '<=' { $cand -le $clause.ver }
                '<'  { $cand -lt $clause.ver }
                '==' { $cand -eq $clause.ver }
                '!=' { $cand -ne $clause.ver }
            }
            if (-not $pass) { $ok = $false; break }
        }
        if ($ok) {
            if ($cand -lt $floor) { return $false }  # would resolve a below-floor Core
            $admitsFloorOrHigher = $true
        }
    }
    return $admitsFloorOrHigher
}

dccmcp discover --dcc-type 3dsmax
$installArgs = @('--dcc-type', '3dsmax', '--dcc-path', $dccPath, '--python', $pythonExe, '--no-update-maintenance', '--json')
$plan = dccmcp install @installArgs | ConvertFrom-Json
if (-not (Test-CoreBaseline $plan.adapter $coreFloor)) {
    throw "Adapter $($plan.adapter.version) resolves Core $($plan.adapter.core_requirement) below $coreFloor; do not install."
}
# Pin the exact version and artifact from the reviewed plan so --execute
# cannot re-resolve a different catalog entry between plan and execution.
$adapterVersion = [string]$plan.adapter.version
$artifactSha256 = [string]$plan.adapter.install.sha256
$execute = dccmcp install @installArgs --version $adapterVersion --execute | ConvertFrom-Json
if ([string]$execute.adapter.version -ne $adapterVersion -or
    [string]$execute.adapter.install.sha256 -ne $artifactSha256) {
    throw "Executed adapter/artifact differs from the reviewed plan; verify the install before connecting."
}
dccmcp verify --dcc-type 3dsmax --dcc-path $dccPath --python $pythonExe --json
```

`install` without `--execute` only produces a plan; `--execute` performs the
package install with consent gating. The check above rejects contradictory
specifiers (for example `>=0.22.3,==0.22.2`), any range that could resolve a
Core below `0.22.2`, and malformed text. The example then pins the reviewed
plan's exact `version` and `sha256` on `--execute` and compares the execution
report, so a catalog refresh cannot swap the artifact between planning and
installation. The currently published `0.2.19` release pins
`>=0.20.24,<0.21.0` and fails this check; because the online catalog and PyPI
still select it, stop rather than install until a compliant release and
catalog entry exist. Follow the plan's `next_steps`, including any host-side
setup it reports.

`verify` checks the installed package with `--python`, but selects the live
instance by DCC type. With several 3ds Max versions installed, a different
running instance can satisfy the readiness probe, and the `verify` report does
not name the instance it probed. In sidecar mode `pid` identifies the sidecar
companion process; the watched 3ds Max host is `host_pid`. Derive the host PID
from the process whose executable lives under `$dccPath`, match that
`host_pid` in `dccmcp list`, then probe **that instance id**:

```powershell
$root = [System.IO.Path]::GetFullPath($dccPath).TrimEnd('\')
$expectedHostPid = @(Get-CimInstance Win32_Process -Filter "Name = '3dsmax.exe'" | Where-Object {
    $_.ExecutablePath -and
    [System.IO.Path]::GetFullPath($_.ExecutablePath).StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)
} | ForEach-Object { $_.ProcessId })
if ($expectedHostPid.Count -ne 1) { throw "Expected one 3dsmax.exe under `$dccPath; found $($expectedHostPid.Count)." }
$instances = dccmcp list --output json | ConvertFrom-Json
$target = @($instances.instances | Where-Object {
    $_.dcc_type -eq '3dsmax' -and $_.host_pid -eq $expectedHostPid[0]
})
if ($target.Count -ne 1) { throw "Expected one 3dsmax instance from `$dccPath; found $($target.Count)." }
$instanceId = $target[0].instance_id
dccmcp wait-ready --dcc-type 3dsmax --instance-id $instanceId --output json
```

The `wait-ready` report echoes the probed `instance_id` under its `instance`
field and reports `ready=true` only when no required readiness field is
missing. Connect agents to `http://127.0.0.1:9765/mcp` only when `verify`
shows `directly_usable=true` **and** `wait-ready` confirms `ready=true` for the
target instance id.

### Host-side supplement

The 3ds Max plugin must be enabled inside the host and remain alive before it
registers an instance. The drag-and-drop MZP release artifact remains available
for this 3ds Max host installation path; it is a host-side supplement, not the
standard CLI workflow and not a replacement for `dccmcp verify`. Its control
script, versioned payload layout, startup hook, and deferred cleanup are
documented in the
[MZP runbook](https://github.com/dcc-mcp/dcc-mcp-3dsmax/blob/main/packaging/README.txt).
Follow the plan's `next_steps` and [`install.md`](install.md), which cross-references both the
MZP and CLI ownership domains, for the host-side startup hook, ownership
boundaries, and upgrade rules.

For operators who need the adapter's own Install SOP v1 lifecycle commands
(for example, a studio-managed deployment without the CLI), the equivalent
direct form is documented in [`install.md`](install.md):

```powershell
python -m pip install --upgrade dcc-mcp-3dsmax
dcc-mcp-3dsmax install --json --dry-run --dcc-path $dccPath --python $pythonExe
dcc-mcp-3dsmax install --json --yes --dcc-path $dccPath --python $pythonExe
dcc-mcp-3dsmax verify --json --dcc-path $dccPath --python $pythonExe
```

## Agent install (recommended)

The fastest way to install is to let your AI agent do it. In Cursor, Claude, or
any MCP-capable agent host, ask:

```text
Please install and verify dcc-mcp-3dsmax with the official dccmcp CLI.

1. Confirm `dccmcp` is on PATH (`dccmcp --version`). If it is missing, ask
   first, then install it with `winget install --id DccMcp.DccMcpCli --exact`
   or `python -m pip install --upgrade dcc-mcp-cli`.
2. Locate my 3ds Max install directory and 3dsmaxpy.exe. If either cannot be
   found, ask me for the absolute path. Reuse these exact values as DCC_PATH
   and PYTHON_EXE in every step below so a multi-version install cannot be
   confused with another instance.
3. Run `dccmcp discover --dcc-type 3dsmax`, then
   `dccmcp install --dcc-type 3dsmax --dcc-path DCC_PATH --python PYTHON_EXE --json`
   to inspect the machine-readable plan. Evaluate `adapter.core_requirement` and
   `adapter.min_core_version` with the satisfiability check above: reject ranges
   that cannot resolve any Core, ranges that admit a Core below `0.22.2`, and
   malformed constraints. The published `0.2.19` release and current install
   feed resolve an older Core, so stop rather than install them. Ask before
   adding `--execute`; when executing, pass `--version <plan version>` and
   confirm the execution report's adapter version and artifact `sha256` match
   the reviewed plan so a catalog refresh cannot swap the artifact.
4. Follow the plan's `next_steps`. If it includes `read-install-instructions`,
   read the adapter `install.md` and complete the host-side startup setup.
5. Run `dccmcp verify --dcc-type 3dsmax --dcc-path DCC_PATH --python PYTHON_EXE --json`
   with the SAME `--dcc-path` and `--python` used at install time. `verify` checks
   the package with that interpreter but probes the first routable instance for
   the DCC type and does not report which one it probed. Derive the host PID from
   the `3dsmax.exe` whose executable path is under DCC_PATH (in sidecar mode
   `host_pid` is the watched host, `pid` is the sidecar companion). Use
   `dccmcp list` to match that `host_pid`, then run
   `dccmcp wait-ready --dcc-type 3dsmax --instance-id <that-id> --output json`
   and require `ready=true` with the echoed `instance.instance_id` matching that
   id. Only that result together with `verify.directly_usable=true` proves the
   intended instance can call typed tools.
6. Configure the MCP host for http://127.0.0.1:9765/mcp only after verification.
```

The agent uses the official CLI, preserves the structured install receipt, and
passes the exact host path and interpreter to both install and verify. The
drag-and-drop MZP remains documented as the host-side release-artifact path.
Repository CI is hermetic and does not claim that a licensed 3ds Max host was
opened.

## Quickstart (inside 3ds Max MAXScript Listener)

```python
import dcc_mcp_3dsmax

# Start on a random instance port; the public gateway stays fixed.
server = dcc_mcp_3dsmax.start_server()

# Progressive loading — discover skills without loading them immediately
n = server.discover_skills()        # scan paths, register tool metadata
server.load_skill("3dsmax-scene")  # lazy-load a specific skill

dcc_mcp_3dsmax.stop_server()
```

## Runtime Bridge

Start the runtime bootstrap inside 3ds Max:

```maxscript
python.ExecuteFile @"C:\path\to\dcc-mcp-3dsmax\examples\start_sidecar_bridge.py"
```

This starts the agent-callable embedded MCP runtime, registers bundled 3ds Max
skills/tools, and routes main-affinity scene edits through the shared
`dcc-mcp-core` 0.20.22 UI dispatcher, dcc-cua 0.4 UI Control, pump abstractions,
gateway guardian, dynamic instance ports, and six-state
readiness probe (process, dispatcher, dcc, skill_catalog, host_execution_bridge,
main_thread_executor). The legacy
random-port `/dispatch` bridge remains available for local diagnostics. The
3ds Max instance is registered with the stable gateway at
`http://127.0.0.1:9765/mcp`.
See `docs/SIDECAR.md` and the bundled skill index in
`docs/BUNDLED_SKILLS.md`.

The bootstrap also installs a `DCC Buddy` menu with Copy Instance ID,
Open Gateway Admin, Server Info, and About commands. Runtime startup is automatic.
3ds Max shutdown triggers cleanup via `#preSystemShutdown`, so the runtime and local bridges are
cleaned up when the host exits.

## Skill Development

Create a skill with `SKILL.md` metadata file and Python scripts:

```python
# my_skill/action_create_box.py
from dcc_mcp_3dsmax.api import max_success, with_max

@with_max
def main(width: float = 100.0, height: float = 100.0, depth: float = 100.0) -> dict:
    import pymxs
    rt = pymxs.runtime

    box_obj = rt.Box(width=width, height=height, depth=depth)
    return max_success("Created box", object_name=str(box_obj))
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DCC_MCP_3DSMAX_METRICS` | Enable Prometheus `/metrics` endpoint | `0` |
| `DCC_MCP_3DSMAX_JOB_STORAGE` | Path to SQLite job database | platform default |
| `DCC_MCP_3DSMAX_DISABLE_EXECUTE_PYTHON` | Disable `execute_python` tool | `0` |
| `DCC_MCP_3DSMAX_DISABLE_ARBITRARY_SCRIPT` | Disable all arbitrary script execution | `0` |
| `DCC_MCP_3DSMAX_ENABLE_GATEWAY_FAILOVER` | Enable gateway failover | `1` |
| `DCC_MCP_3DSMAX_SKILL_PATHS` | Extra skill search paths (semicolon-separated) | None |
| `DCC_MCP_3DSMAX_BRIDGE_PORT` | Runtime bridge localhost port | random |
| `DCC_MCP_3DSMAX_BOOTSTRAP_PATHS` | Extra package Python roots for startup bootstrapping | None |
| `DCC_MCP_PYTHONPATHS` | Shared package Python roots for Rez/pipeline launchers | None |
| `DCC_MCP_3DSMAX_ROOT` | Adapter package root; startup probes `python`, `python37`, `src`, and root | None |
| `DCC_MCP_CORE_ROOT` | `dcc-mcp-core` package root; startup probes `python`, `python37`, `src`, and root | None |
| `DCC_MCP_SERVER_ROOT` | Fallback `dcc-mcp-server` package root for Rez/pipeline launches | None |
| `DCC_MCP_SERVER_BIN` | Explicit `dcc-mcp-server` executable path for sidecar mode | bundled payload |
| `DCC_MCP_REGISTRY_DIR` | Optional shared gateway/sidecar registry override | core default |

Normal MZP installs do not need `DCC_MCP_3DSMAX_PORT` or
`DCC_MCP_GATEWAY_PORT`: the adapter uses an internal ephemeral MCP port and the
shared gateway default.

For Rez-style deployment, launch 3ds Max with package roots in the environment
instead of copying packages into the user scripts folder. A pipeline package
cache can expose paths such as `<package-cache>/dcc_mcp_core`,
`<package-cache>/dcc_mcp_3dsmax`, and `<package-cache>/dcc_mcp_server`
through the root variables above.
The MZP installer uses isolated version directories under
`<user scripts>/dcc_mcp_3dsmax/versions/`, so installing a new payload does not
delete the version that may already be loaded by the running 3ds Max process.
After install, the active payload is added to `sys.path`, obsolete payload
directories are cleaned up where possible, and the runtime is started. The
generated startup script repeats that activation on future 3ds Max launches, so
the bridge comes back automatically after restart.
Uninstall cleanup uses the import-light lifecycle helpers from `dcc-mcp-core`
when available, so locked native files are reported as restart-required instead
of disappearing into a generic `PermissionError`.

## Requirements

- 3ds Max 2017 or later (Python 3.x with pymxs support)
- Python >= 3.7
- dcc-mcp-core >= 0.22.2
- dcc-mcp-server >= 0.22.2

## License

MIT
