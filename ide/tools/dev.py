"""Local build and RAM-only remote deployment for the existing Gizmo ABI."""
import argparse, fcntl, ipaddress, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()
SDK = ROOT.parent / "sdk"
LLVM = Path(os.environ.get("LLVM_MOS_SDK", str(HOME / ".local/opt/llvm-mos-v23.4.0"))) / "bin"
MANAGE = ROOT.parent / "tools/gizmo_manage.py"
BUILD_ROOT = Path(os.environ.get("HB_BUILD_ROOT", str(ROOT.parent / "build" / "ide")))
LAN_NETWORKS = tuple(ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16"))
LIMIT = 8192  # Current Link3 RAM loader client limit, not the disk loader limit.

def command(*args, capture=False):
    return subprocess.run([str(x) for x in args], check=True, text=True,
                          stdout=subprocess.PIPE if capture else None).stdout

def remote(*args, capture=False):
    host = os.environ.get("GIZMO_HOST", "")
    if not host:
        raise ValueError("Set GIZMO_HOST to the paired Gizmo LAN IPv4 address.")
    try:
        addr = ipaddress.IPv4Address(host)
    except ValueError:
        raise ValueError("GIZMO_HOST must be a local IPv4 address.") from None
    if not any(addr in net for net in LAN_NETWORKS):
        raise ValueError("GIZMO_HOST must be a private or link-local LAN address.")
    key = Path(os.environ.get("GIZMO_KEY_FILE", str(HOME / ".gizmo/management.key"))).expanduser()
    return command(sys.executable, "-B", MANAGE, "--host", host, "--key-file", key,
                   "--timeout", "5", *args, capture=capture)

def build(source):
    source = Path(source).resolve()
    if not source.is_file() or source.suffix.lower() != ".s":
        raise ValueError("Open a .s assembly source in the Gizmo workspace.")
    if not source.is_relative_to(ROOT / "src"):
        raise ValueError("Source must be inside this workspace's src directory.")
    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    job = Path(os.environ["HB_JOB_DIR"]) if os.environ.get("HB_JOB_DIR") else Path(tempfile.mkdtemp(prefix="job.", dir=BUILD_ROOT))
    out = job / "app"
    out.mkdir(exist_ok=True)
    obj, elf, image = (out / (source.stem + ext) for ext in (".o", ".elf", ".bin"))
    command(LLVM / "clang", "--target=mos", "-mcpu=mos65c02",
            "-I", SDK, "-I", source.parent, "-c", source, "-o", obj)
    command(LLVM / "ld.lld", "-T", SDK / "app.ld", obj, "-o", elf)
    command(LLVM / "llvm-objcopy", "-O", "binary", elf, image)
    size = image.stat().st_size
    if not 1 <= size <= LIMIT:
        raise ValueError(f"RAM image is {size} bytes; Link3 limit is {LIMIT}.")
    print(f"BUILD PASS: {size} bytes, entry $2000\n{image}", flush=True)
    return image

def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="action", required=True)
    for name in ("build", "run"):
        a = s.add_parser(name)
        a.add_argument("source", type=Path, nargs="?", default=ROOT/"src/hello.s")
        if name == "run":
            a.add_argument("--expect")
            a.add_argument("--detach", action="store_true", help="Run an interactive application; use collect/key.")
    s.add_parser("status")
    s.add_parser("collect")
    a = s.add_parser("key", help="Send one byte to an already-running application.")
    a.add_argument("hexbyte")
    a = p.parse_args()
    if a.action == "status":
        remote("status")
    elif a.action == "collect":
        remote("collect")
    elif a.action == "key":
        remote("key", a.hexbyte)
    else:
        image = build(a.source)
        if a.action == "run":
            lock_path = BUILD_ROOT / "gizmo-device.lock"
            with lock_path.open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                status = remote("status", capture=True)
                print(status, end="", flush=True)
                if "GizmoOS link3 / native ABI 1.0" not in status or "shell ready" not in status:
                    raise RuntimeError("Target is not the expected idle Link3 / ABI 1.0 device; not uploading.")
                opts = ["--run-timeout", "30"]
                if a.expect: opts += ["--expect", a.expect]
                if a.detach: opts += ["--detach"]
                remote("run", image, *opts)
                if not a.detach: remote("status")

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as e:
        sys.exit(f"Gizmo IDE: {e}")
