#!/usr/bin/env python3
"""Extend the preserved background launcher to verified private-bank browser development artifacts.

The original background configurator and the v2 supervisor remain unchanged.
Derived images must pass the browser builder's complete source/write audit.
"""
import argparse
import configparser
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import errno
import socket

sys.dont_write_bytecode = True
from configure_pcsx2 import ROOT, DEFAULT_EMULATOR
from disc import identity
import pcsx2_runtime_background as background
import pcsx2_runtime_background_v2 as supervisor

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-dir", type=Path, required=True)
    p.add_argument("--build-report", type=Path, required=True)
    p.add_argument("--bios", type=Path, default=ROOT / "bios/Scph70000.bin")
    p.add_argument("--emulator", type=Path, default=DEFAULT_EMULATOR)
    p.add_argument("--pine", action="store_true")
    p.add_argument("--statefile", type=Path)
    p.add_argument("--offline-adapter", action="store_true", help="Enable emulated DEV9 with this process tree's OS network access denied")
    args = p.parse_args()
    run = args.run_dir.resolve()
    if not run.is_relative_to((ROOT / "work").resolve()) or run.exists():
        p.error("Use a new isolated work/ folder")
    if (args.offline_adapter or args.pine) and os.environ.get("KOF94_NATIVE_RUNTIME") != "1":
        policy_path = run.parent / (run.name + "-local-only.sb")
        temporary = Path(tempfile.mkdtemp(prefix="kof94-pine-", dir="/private/tmp")) if args.pine else None
        socket_path = temporary / "pcsx2.sock.28211" if temporary else None
        policy = "(version 1)\n(allow default)\n(deny network*)\n"
        if socket_path:
            policy += '(allow network-bind network-inbound network-outbound (literal "' + str(socket_path) + '"))\n'
        with policy_path.open("x") as stream:
            stream.write(policy)
        env = {**os.environ, "KOF94_NATIVE_RUNTIME": "1", "KOF94_RUNTIME_POLICY": str(policy_path)}
        if temporary:
            env.update({"TMPDIR": str(temporary) + "/", "KOF94_PINE_SOCKET": str(socket_path)})
        os.execve("/usr/bin/sandbox-exec", ["/usr/bin/sandbox-exec", "-f", str(policy_path),
                                           sys.executable, "-B", str(Path(__file__).resolve()), *sys.argv[1:]], env)
    transport_check = None
    if args.offline_adapter or args.pine:
        policy_path = Path(os.environ.get("KOF94_RUNTIME_POLICY", ""))
        if policy_path != run.parent / (run.name + "-local-only.sb") or not policy_path.is_file():
            p.error("Missing exact runtime sandbox policy")
        expected_policy = "(version 1)\n(allow default)\n(deny network*)\n"
        if args.pine:
            local_socket = os.environ.get("KOF94_PINE_SOCKET")
            if not local_socket or Path(local_socket).name != "pcsx2.sock.28211":
                p.error("Missing exact isolated PINE socket")
            expected_policy += '(allow network-bind network-inbound network-outbound (literal "' + local_socket + '"))\n'
        if policy_path.read_text() != expected_policy:
            p.error("Runtime sandbox policy differs")
        denied = {}
        for operation in ("bind", "connect"):
            probe_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                getattr(probe_socket, operation)(("127.0.0.1", 9 if operation == "connect" else 0))
            except OSError as error:
                denied[operation] = error.errno in (errno.EPERM, errno.EACCES)
            else:
                denied[operation] = False
            finally:
                probe_socket.close()
        if not all(denied.values()):
            p.error("Runtime process is not subject to the required network denial")
        transport_check = {"policy": {"path": str(policy_path.relative_to(ROOT)), **identity(policy_path)}, "actual_process_TCP_bind_connect_denied": denied}
    if args.build_report:
        report_path = args.build_report.resolve(strict=True)
        report = json.loads(report_path.read_text())
        if report["release_eligible"] is not False or report["input_policy"] != "development-poc-only":
            p.error("Expected a non-release browser experiment")
        iso = ROOT / report["artifact"]["path"]
        original = ROOT / report["source"]["path"]
        command = [sys.executable, "-B", str(ROOT / "tools/browser_private_bank.py"), "--iso", str(original),
                   "--inputs", str(ROOT / report["inputs"]["path"]), "--output-dir", str(report_path.parent), "--verify"]
        if report["purpose"] != "native-font-preserving-private-bank-browser" or report["boot_intervention"]:
            p.error("This launcher requires the normal game boot route")
        subprocess.run(command, check=True, timeout=120)
        expected = {k: report["artifact"][k] for k in ("size_bytes", "sha256")}
        original_verify = supervisor.verify
        def verify_derived(candidate, profile):
            if candidate != iso or identity(candidate) != expected:
                raise ValueError("Derived runtime artifact differs from its audited build")
            return {**expected, "build_report": {"path": str(report_path.relative_to(ROOT)), **identity(report_path)},
                    "immutable_source": report["source"], "boot_intervention": report["boot_intervention"]}
        supervisor.verify = verify_derived
    else:
        originals = list(ROOT.glob("*.iso"))
        if len(originals) != 1:
            p.error("Expected one registered original ISO")
        iso = originals[0].resolve()
    run.mkdir(parents=True)
    configured = background.configure_background(args.bios.resolve(strict=True), args.emulator, run / "runtime-data")
    ini_path = run / "runtime-data/PCSX2/inis/PCSX2.ini"
    settings = configparser.ConfigParser(interpolation=None, strict=False)
    settings.optionxform = str
    settings.read(ini_path)
    settings["EmuCore"]["EnablePINE"] = str(args.pine).lower()
    settings["EmuCore"]["PINESlot"] = "28211"
    # NF25's pointer uses the left analog stick. Use only function-key bindings
    # in this isolated configuration and remove conflicting local hotkeys.
    analog = {"LLeft": "F14", "LRight": "F15", "LUp": "F16", "LDown": "F6"}
    for axis, key in analog.items():
        settings["Pad1"][axis] = "Keyboard/" + key
    for action, binding in list(settings["Hotkeys"].items()):
        if any("Keyboard/" + key == binding for key in analog.values()):
            settings["Hotkeys"][action] = ""
    if args.offline_adapter:
        settings["DEV9/Eth"].update({"EthEnable": "true", "EthApi": "Sockets", "EthDevice": "Auto"})
    with ini_path.open("w") as stream:
        settings.write(stream)
    subprocess.run([str(args.emulator), "-datapath", str(run / "runtime-data"), "-testconfig"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45)
    background.write_new(run / "configuration-check.json", {**configured, "pine": args.pine, "offline_adapter": args.offline_adapter,
                                                            "external_network_denied": args.offline_adapter or args.pine, "local_pine_socket": os.environ.get("KOF94_PINE_SOCKET"), "sandbox_policy": os.environ.get("KOF94_RUNTIME_POLICY"), "transport_check": transport_check, "final_settings_checked": True})
    shutil.copy2(Path(__file__), run / Path(__file__).name)
    background.write_new(run / "entrypoint.json", {"path": str(Path(__file__).relative_to(ROOT)), **identity(Path(__file__)),
                                                   "uses_preserved_configurator": "tools/pcsx2_runtime_background.py",
                                                   "uses_preserved_supervisor": "tools/pcsx2_runtime_background_v2.py",
                                                   "local_pine_socket": os.environ.get("KOF94_PINE_SOCKET"), "statefile_loads": int(args.statefile is not None), "memory_interventions": 0})
    supervisor.launch(iso, args.emulator, run / "runtime-data", run / "boot.log", args.statefile)

if __name__ == "__main__":
    main()
