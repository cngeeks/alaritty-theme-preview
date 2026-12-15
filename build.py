#!/usr/bin/env python3
"""Turn alacritty-theme/*.toml into themes.js for the static preview page."""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
THEME_DIR = ROOT / "alacritty-theme" / "themes"
IMAGE_DIR = ROOT / "alacritty-theme" / "images"
OUT = ROOT / "themes.js"

ANSI = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
WANTED = {
    "colors.primary": {"background", "foreground"},
    "colors.normal": set(ANSI),
    "colors.bright": set(ANSI),
    "colors.cursor": {"cursor", "text"},
    "colors.selection": {"background", "text", "foreground"},
}


def strip_comment(line):
    out = []
    quote = ""
    for ch in line:
        if quote:
            out.append(ch)
            if ch == quote:
                quote = ""
            continue
        if ch in "'\"":
            quote = ch
            out.append(ch)
            continue
        if ch == "#":
            break
        out.append(ch)
    return "".join(out).strip()


def unquote(raw):
    raw = raw.strip().rstrip(",")
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "'\"":
        return raw[1:-1]
    return None


def normalize_color(value):
    if value is None:
        return None
    if value in ("CellForeground", "CellBackground", "None"):
        return value
    hex_color = value
    if hex_color.startswith(("0x", "0X")) and len(hex_color) == 8:
        hex_color = "#" + hex_color[2:]
    if len(hex_color) == 4 and hex_color[0] == "#":
        hex_color = "#" + "".join(ch * 2 for ch in hex_color[1:])
    if len(hex_color) == 7 and hex_color[0] == "#" and all(
        ch in "0123456789abcdefABCDEF" for ch in hex_color[1:]
    ):
        return hex_color.lower()
    return None


def display_name(stem):
    parts = []
    for part in stem.split("_"):
        if part.lower() != part:
            parts.append(part)
        elif part[:1].isdigit():
            parts.append(part)
        else:
            parts.append(part[:1].upper() + part[1:] if part else part)
    return " ".join(parts)


def parse_theme(path):
    sections = {}
    section = ""
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = strip_comment(raw)
        if not line:
            continue
        if line.startswith("[["):
            section = ""
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            continue
        if section not in WANTED or "=" not in line or "{" in line:
            continue
        key, raw_value = line.split("=", 1)
        key = key.strip()
        if key not in WANTED[section]:
            continue
        color = normalize_color(unquote(raw_value))
        if color is None:
            continue
        sections.setdefault(section, {})[key] = color
    return sections


def color_lists(parsed, primary):
    normal = parsed.get("colors.normal", {})
    bright = parsed.get("colors.bright", {})
    no_bright = not bright
    normal_list = []
    bright_list = []
    gaps = []
    for name in ANSI:
        base = normal.get(name)
        alt = bright.get(name)
        if base is None and alt is None:
            base = primary["foreground"]
            gaps.append(name)
        elif base is None:
            base = alt
            gaps.append("normal." + name)
        if alt is None:
            alt = base
            if not no_bright:
                gaps.append("bright." + name)
        normal_list.append(base)
        bright_list.append(alt)
    return normal_list, bright_list, no_bright, gaps


def repo_meta():
    repo = ROOT / "alacritty-theme"
    rev = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], text=True
    ).strip()
    date = subprocess.check_output(
        ["git", "-C", str(repo), "log", "-1", "--format=%cs"], text=True
    ).strip()
    return rev, date


def main():
    if not THEME_DIR.is_dir():
        raise SystemExit(f"missing {THEME_DIR}; clone alacritty-theme first")
    images = {path.stem.lower(): path.name for path in IMAGE_DIR.glob("*.png")}
    themes = []
    for path in sorted(THEME_DIR.glob("*.toml"), key=lambda item: item.name.lower()):
        parsed = parse_theme(path)
        primary = parsed.get("colors.primary", {})
        normal = parsed.get("colors.normal")
        if "background" not in primary or "foreground" not in primary or not normal:
            raise SystemExit(f"{path.name}: missing primary background/foreground or normal colors")
        normal_list, bright_list, no_bright, gaps = color_lists(parsed, primary)
        cursor = parsed.get("colors.cursor", {})
        selection = parsed.get("colors.selection", {})
        theme = {
            "id": path.stem,
            "name": display_name(path.stem),
            "bg": primary["background"],
            "fg": primary["foreground"],
            "normal": normal_list,
            "bright": bright_list,
            "noBright": no_bright,
            "cursor": cursor.get("cursor"),
            "cursorText": cursor.get("text"),
            "selection": selection.get("background"),
            "selectionText": selection.get("text") or selection.get("foreground"),
            "image": images.get(path.stem.lower()),
        }
        if gaps:
            theme["gaps"] = gaps
        themes.append(theme)
    rev, date = repo_meta()
    payload = {
        "source": "https://github.com/alacritty/alacritty-theme",
        "rev": rev,
        "date": date,
        "count": len(themes),
    }
    text = (
        "/* Generated by build.py. Do not edit. */\n"
        f"window.THEME_META = {json.dumps(payload, ensure_ascii=False)};\n"
        f"window.THEMES = {json.dumps(themes, ensure_ascii=False)};\n"
    )
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.name}: {len(themes)} themes @ {rev}")


if __name__ == "__main__":
    main()
