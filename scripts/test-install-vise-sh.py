#!/usr/bin/env python3
"""Syntax and behavior checks for scripts/Install-VISE.sh."""

from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

INSTALLER = Path(__file__).resolve().parent / "Install-VISE.sh"
ROOT = INSTALLER.parent.parent

BASH_CANDIDATES = (
    os.environ.get("BASH") or "",
    r"C:\Program Files\Git\bin\bash.exe",
    r"C:\Program Files\Git\usr\bin\bash.exe",
    shutil.which("bash") or "",
)


def _working_bash() -> str | None:
    seen: set[str] = set()
    for candidate in BASH_CANDIDATES:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        if not Path(candidate).is_file() and shutil.which(candidate) is None:
            continue
        try:
            probe = subprocess.run(
                [candidate, "-c", "echo ok"],
                capture_output=True,
                text=True,
                timeout=30,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        if probe.returncode == 0 and "ok" in probe.stdout:
            return candidate
    return None


BASH = _working_bash()


def _bash_path(path: Path) -> str:
    text = str(path)
    if os.name != "nt" or BASH is None:
        return text
    converted = subprocess.run(
        [BASH, "-lc", 'cygpath -u "$1"', "cygpath", text],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if converted.returncode == 0 and converted.stdout.strip():
        return converted.stdout.strip()
    return text


@unittest.skipUnless(BASH is not None, "bash is not available")
class InstallViseShBashTests(unittest.TestCase):
    def run_installer(self, *args: str, env: dict[str, str] | None = None, check: bool = False) -> subprocess.CompletedProcess[str]:
        merged = os.environ.copy()
        merged.pop("WINEDLLOVERRIDES", None)
        if env:
            merged.update(env)
        result = subprocess.run(
            [BASH, _bash_path(INSTALLER), *args],
            capture_output=True,
            text=True,
            timeout=120,
            env=merged,
            cwd=str(ROOT),
        )
        if check:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_bash_syntax(self) -> None:
        result = subprocess.run(
            [BASH, "-n", _bash_path(INSTALLER)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_flag_parsing(self) -> None:
        help_run = self.run_installer("--help", check=True)
        self.assertIn("--doctor", help_run.stdout)
        self.assertIn("--install", help_run.stdout)
        self.assertIn("LD_PRELOAD", help_run.stdout)
        self.assertIn("xinput1_4=n,b", help_run.stdout)

        unknown = self.run_installer("--not-a-real-flag")
        self.assertNotEqual(unknown.returncode, 0)
        self.assertIn("Unknown option", unknown.stderr)

        platform = self.run_installer("--platform", "freebsd")
        self.assertNotEqual(platform.returncode, 0)
        self.assertIn("Invalid --platform", platform.stderr)

        missing = self.run_installer("--target")
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("Missing value", missing.stderr)

        extra = self.run_installer("--doctor", "one", "two")
        self.assertNotEqual(extra.returncode, 0)
        self.assertIn("Unexpected positional argument", extra.stderr)

    def test_pengvin_mods_manager_drop_and_spaces(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "My PengVIn"
            mods = root / "Mods"
            mods.mkdir(parents=True)
            (mods / "libvise_core.so").write_bytes(b"not-a-real-elf")
            (mods / "libvise-luau.so").write_bytes(b"not-a-plugin")
            (root / "pengvin.toml").write_text("name = 'pengvin'\n", encoding="utf-8")
            (root / "run.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            plugins = root / "plugins"
            plugins.mkdir()
            (plugins / "libvise-luau.so").write_bytes(b"real-plugin")
            core = root / "libvise_core.so"
            core.write_bytes(b"real-core")
            core.chmod(core.stat().st_mode & ~stat.S_IXUSR & ~stat.S_IXGRP & ~stat.S_IXOTH)

            doctor = self.run_installer("--doctor", _bash_path(root))
            combined = doctor.stdout + doctor.stderr
            self.assertIn("PengVIn mods/ manager folder", combined)
            self.assertIn("LD_PRELOAD", combined)
            self.assertIn("run.sh", combined)
            self.assertIn(str(mods.name), combined)
            self.assertNotIn("Unexpected positional argument", combined)

    def test_mods_drop_ignored_outside_pengvin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "unrelated"
            mods = root / "mods"
            mods.mkdir(parents=True)
            (mods / "libvise_core.so").write_bytes(b"x")
            (root / "game.exe").write_bytes(b"MZ")
            doctor = self.run_installer("--doctor", _bash_path(root))
            combined = doctor.stdout + doctor.stderr
            self.assertNotIn("manager folder", combined)

    def test_proton_winedlloverrides_and_overlay(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "PengVIn"
            root.mkdir()
            (root / "run.sh").write_text("#!/bin/sh\n", encoding="utf-8")
            (root / "pengvin.exe").write_bytes(b"MZ")
            (root / "xinput1_4.dll").write_bytes(b"MZ")
            (root / "vise_core.dll").write_bytes(b"MZ")
            plugins = root / "plugins"
            plugins.mkdir()
            disabled = plugins / ".disabled"
            disabled.mkdir()
            (disabled / "Kerosene.asi").write_bytes(b"ViceHook")
            (plugins / "custom_menu.asi").write_bytes(b"imports ViceHook.dll")
            (root / "vise.ini").write_text(
                "# enable_overlay = false\n[vise]\nenable_overlay = false\n",
                encoding="utf-8",
            )

            missing = self.run_installer("--doctor", _bash_path(root), env={"WINEDLLOVERRIDES": "xinput1_4=b"})
            combined = missing.stdout + missing.stderr
            self.assertIn('WINEDLLOVERRIDES="xinput1_4=n,b"', combined)
            self.assertIn("enable_overlay = false", combined)
            self.assertIn("ViceHook", combined)
            self.assertIn("custom_menu.asi", combined)
            self.assertNotIn(".disabled", combined)

            present = self.run_installer(
                "--doctor",
                _bash_path(root),
                env={"WINEDLLOVERRIDES": "mmdevapi=b;xinput1_4=n,b"},
            )
            ok_text = present.stdout + present.stderr
            self.assertIn("WINEDLLOVERRIDES includes xinput1_4=n,b", ok_text)
            self.assertNotIn("missing WINEDLLOVERRIDES", ok_text)

            (root / "vise.ini").write_text("enable_overlay = true\n", encoding="utf-8")
            enabled = self.run_installer("--doctor", _bash_path(root), env={"WINEDLLOVERRIDES": "xinput1_4=n,b"})
            self.assertNotIn("ViceHook plugins are present", enabled.stdout + enabled.stderr)

    def test_install_warns_before_copy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "PengVIn"
            dropped = root / "mods"
            dropped.mkdir(parents=True)
            (dropped / "libvise_core.so").write_bytes(b"drop")
            (root / "pengvin.toml").write_text("name='pengvin'\n", encoding="utf-8")
            (root / "pengvin").write_bytes(b"\x7fELF")
            result = self.run_installer("--install", _bash_path(root), "--dry-run")
            combined = result.stdout + result.stderr
            self.assertIn("manager folder", combined)
            self.assertIn("LD_PRELOAD", combined)
            self.assertTrue((dropped / "libvise_core.so").is_file())

    def test_nonexecutable_core_warns_when_bit_is_honored(self) -> None:
        script = r"""
set -euo pipefail
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
mkdir -p "$root/runner"
printf 'x' > "$root/runner/libvise_core.so"
chmod a-x "$root/runner/libvise_core.so"
if [ -x "$root/runner/libvise_core.so" ]; then
  echo SKIP_NO_EXEC_BIT
  exit 0
fi
bash "$1" --doctor "$root/runner"
"""
        result = subprocess.run(
            [BASH, "-c", script, "bash", _bash_path(INSTALLER)],
            capture_output=True,
            text=True,
            timeout=120,
            cwd=str(ROOT),
        )
        combined = result.stdout + result.stderr
        if "SKIP_NO_EXEC_BIT" in combined:
            self.skipTest("filesystem does not honor the executable bit")
        self.assertIn("is not executable", combined)
        self.assertIn("chmod +x", combined)


class InstallViseShStaticTests(unittest.TestCase):
    def setUp(self) -> None:
        self.text = INSTALLER.read_text(encoding="utf-8")

    def test_strict_mode_and_required_checks(self) -> None:
        self.assertIn("set -euo pipefail", self.text)
        self.assertIn("warn_pengvin_mods_manager_drop", self.text)
        self.assertIn("check_proton_winedlloverrides", self.text)
        self.assertIn("check_libvise_core_executable", self.text)
        self.assertIn("warn_overlay_disabled_with_vicehook", self.text)
        self.assertIn('*/mods/*', self.text)
        self.assertIn('*/Mods/*', self.text)
        self.assertIn("xinput1_4=n,b", self.text)
        self.assertIn("enable_overlay", self.text)
        self.assertIn("ViceHook", self.text)
        self.assertIn('LD_PRELOAD="$PWD/libvise_core.so"', self.text)
        for action in ("run_doctor", "run_install"):
            self.assertIn("linux_install_checks", self.text)
            body = self.text.split(f"{action}()", 1)[1].split("\nrun_", 1)[0]
            self.assertIn('linux_install_checks "$target"', body)

    def test_no_unquoted_target_expansions(self) -> None:
        code = re.sub(r"<<'PY'.*?^PY$", "", self.text, flags=re.M | re.S)
        offenders = []
        for number, line in enumerate(code.splitlines(), 1):
            state = ""
            i = 0
            while i < len(line):
                ch = line[i]
                if state == "":
                    if ch == "#":
                        break
                    if ch in ("'", '"'):
                        state = ch
                    elif line.startswith("$target", i) or line.startswith("${target}", i):
                        # "$target" is quoted. A bare $target (or one glued on after a word) is not.
                        if i == 0 or line[i - 1] != '"':
                            offenders.append(f"{number}:{line.strip()}")
                            break
                elif state == "'":
                    if ch == "'":
                        state = ""
                elif ch == "\\":
                    i += 1
                elif ch == '"':
                    state = ""
                i += 1
        self.assertEqual(offenders, [])

    def test_paths_with_spaces_are_quoted_in_checks(self) -> None:
        for snippet in (
            'find "$root"',
            'linux_install_checks "$target"',
            'linux_install_checks "$resolved"',
            '"$target/libvise_core.so"',
            '"$target/vise.ini"',
            '"$PYTHON_BIN" - "$ini" "$target"',
        ):
            self.assertIn(snippet, self.text)


if __name__ == "__main__":
    unittest.main()
