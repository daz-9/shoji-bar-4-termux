#!/usr/bin/env python3
"""Patch AntiWebUI and shoji-bar-4 for Termux aarch64-linux-android + SwayFX."""
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1]).resolve()
anti_src = root / "AntiWebUI" / "src"
shoji = root / "shoji-bar-4"

# 1. Widen cfg(target_os = "linux") -> cfg(any(target_os = "linux", target_os = "android"))
changed = 0
for p in list(anti_src.rglob("*.rs")) + list(anti_src.rglob("Cargo.toml")):
    txt = p.read_text()
    if 'target_os = "linux"' not in txt:
        continue
    new_lines = []
    mod = False
    for line in txt.splitlines(True):
        if 'target_os = "linux"' in line and 'target_env = "gnu"' not in line:
            new_line = line.replace(
                'target_os = "linux"',
                'any(target_os = "linux", target_os = "android")',
            )
            new_line = re.sub(
                r'any\(([^)]*?)any\(target_os = "linux", target_os = "android"\)',
                r'any(\1target_os = "linux", target_os = "android"',
                new_line,
            )
            if new_line != line:
                mod = True
            new_lines.append(new_line)
        else:
            new_lines.append(line)
    if mod:
        p.write_text("".join(new_lines))
        changed += 1
print(f"[patch] Widened target_os gates in {changed} AntiWebUI files")

# 2. Point shoji-bar-4 Cargo.toml to local patched AntiWebUI
cargo_toml = shoji / "Cargo.toml"
ct = cargo_toml.read_text()
ct = ct.replace(
    'git = "https://github.com/bea4dev/AntiWebUI.git", branch = "main", features =',
    'path = "../AntiWebUI/src/anti-webui", features =',
)
ct = ct.replace(
    'anti-webui-md3e = { git = "https://github.com/bea4dev/AntiWebUI.git", branch = "main" }',
    'anti-webui-md3e = { path = "../AntiWebUI/src/anti-webui-md3e" }',
)
cargo_toml.write_text(ct)

# 3. Strip ShojiWM theme socket & PAM lockscreen from shoji-bar-4/src/main.rs
main_rs = shoji / "src" / "main.rs"
mt = main_rs.read_text()
mt = mt.replace("            wm::share_theme();\n", "")
mt = mt.replace("            lock::install();\n", "")
main_rs.write_text(mt)

# 4. Stub pam.rs (Termux has no libpam.so)
(shoji / "src" / "pam.rs").write_text(
    """//! Stubbed PAM authentication for Termux/Android (no libpam.so).

#[allow(dead_code)]
pub enum Refused {
    WrongPassword,
    Told(String),
    Other(String),
}

#[allow(dead_code)]
pub fn authenticate(_user: &str, _password: String) -> Result<(), Refused> {
    Err(Refused::Other("PAM is unavailable on Termux/Android".into()))
}
"""
)

# 5. Double top bar height (38 -> 76) and triple quick settings width (396 -> 1188)
placement_rs = shoji / "src" / "placement.rs"
pt = placement_rs.read_text()
assert "pub const HEIGHT: i32 = 38;" in pt
placement_rs.write_text(pt.replace("pub const HEIGHT: i32 = 38;", "pub const HEIGHT: i32 = 76;"))

qs_rs = shoji / "src" / "quick_settings.rs"
qt = qs_rs.read_text()
assert "const WIDTH: f32 = 396.0;" in qt
qs_rs.write_text(qt.replace("const WIDTH: f32 = 396.0;", "const WIDTH: f32 = 1188.0;"))

print("[patch] Patched shoji-bar-4 for SwayFX/Termux (2x bar height, 3x quick settings width)")
