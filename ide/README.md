# Gizmo 6502 IDE

A dedicated VS Code workspace for native W65C02S assembly on Gizmo/OS, using
the repository's LLVM-MOS SDK and authenticated GizmoLink management client.
No monitor or keyboard is required on the target.

## Setup

- Install Python 3.10+ and the LLVM-MOS SDK. Set `LLVM_MOS_SDK` to its root
  directory (default: `~/.local/opt/llvm-mos-v23.4.0`).
- Open `ide/Gizmo-6502.code-workspace` in VS Code on macOS or a compatible
  POSIX host. The workspace and starter program are independent of firmware
  builds. macOS was tested; other hosts have not been physically qualified.
- For remote tasks only, pair a Link3 / ABI 1.0 Gizmo following
  [GizmoLink](../docs/GIZMOLINK.md). Set `GIZMO_HOST` to its private LAN IPv4
  address in your launch environment. The existing key remains outside the
  checkout at `~/.gizmo/management.key`; override with `GIZMO_KEY_FILE` if
  required. Never store a key or actual device address in source.
- On HBU hosts, optionally set `GIZMO_HBU_LAUNCHER=1` to route builds through
  the existing work-volume launcher. Otherwise outputs go to ignored
  `build/ide/` directories. Start VS Code from the configured environment
  so tasks inherit it.

## Use

1. Open and save `src/hello.s`.
2. Cmd+Shift+B (macOS), or Run Build Task, assembles the active source.
3. Select **Gizmo: Build and run active source (RAM)** to deploy it explicitly.
4. **Gizmo: Run self-test (RAM)** builds the starter and checks its output.
   **Gizmo: Status** and **Gizmo: Collect output** provide remote diagnostics.

Terminal equivalents (from `ide/`):

    ./gizmo build src/hello.s
    ./gizmo run src/hello.s --expect "GIZMO IDE PASS"
    ./gizmo status

For trusted interactive apps, use `./gizmo run src/myapp.s --detach`,
then `./gizmo collect` and `./gizmo key 1b` (Escape, if supported by the app).
Do not start another deployment while a program is running.

## Constraints

Application entry is $2000; the current Link3 RAM management client accepts
1–8192 bytes. Preserve kernel memory and stack balance; return with RTS.
See [SDK](../sdk/README.md) and [native ABI](../kernel/README.md).
Only run trusted native code: it is not sandboxed. Network operations
are explicit and paired; there are no automatic tasks, firmware flashing,
release operations or storage writes in this IDE workflow.

The starter's 73-byte binary was transferred with SHA-256 verification and
executed successfully on a physical headless W65C02S on December 29, 2026
using the original local workspace. The repository variant is separately
host-build tested; no new hardware deployment is implied by this commit.

Licensed under the repository's GPL-3.0-only terms.
