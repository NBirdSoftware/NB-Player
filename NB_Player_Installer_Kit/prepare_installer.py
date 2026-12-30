"""Generate exact NSIS install/uninstall manifests from a built NB Player."""
from pathlib import Path
import hashlib
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DIST = ROOT / "dist" / "NBPlayer"
TYPES = ".mp4 .mkv .avi .mov .webm .m4v .wmv .mpg .mpeg .ts .m2ts .flv .mp3 .wav .flac .aac .m4a .ogg .opus .wma .aiff".split()

def escape(value):
    return str(value).replace("$", "$$").replace('"', '$\\"')

def windows_path(path):
    return str(path).replace("/", "\\")

def pe_machine(path):
    with path.open("rb") as f:
        if f.read(2) != b"MZ":
            raise ValueError(f"Not a Windows binary: {path}")
        f.seek(60)
        offset = struct.unpack("<I", f.read(4))[0]
        f.seek(offset)
        if f.read(4) != b"PE\0\0":
            raise ValueError(f"Bad PE header: {path}")
        return struct.unpack("<H", f.read(2))[0]

def generate(dist, out, notices=None):
    if "$" in str(dist.resolve()) or "$" in str(out.resolve()):
        raise ValueError("Move the project to a folder without dollar signs in the path.")
    exe = dist / "NBPlayer.exe"
    internal = dist / "_internal"
    if not exe.is_file() or not internal.is_dir():
        raise ValueError("Run the v1.8 build.bat in the original project first.")
    bins = next((p for p in (internal / "bin", dist / "bin") if (p / "ffmpeg.exe").is_file() and any((p / n).is_file() for n in ("libmpv-2.dll", "mpv-2.dll"))), None)
    if bins is None:
        raise ValueError("Built app is missing FFmpeg or libmpv. Rebuild with both engines.")
    mpv = next(bins / n for n in ("libmpv-2.dll", "mpv-2.dll") if (bins/n).is_file())
    for p in (exe, bins/"ffmpeg.exe", mpv):
        if pe_machine(p) != 0x8664:
            raise ValueError(f"Expected an x64 Windows binary: {p}")
    files = [(p, p.relative_to(dist)) for p in dist.rglob("*") if p.is_file()]
    if notices and notices.is_dir():
        files += [(p, Path("Third-party-notices") / p.relative_to(notices)) for p in notices.rglob("*") if p.is_file()]
    seen = set()
    install, uninstall, dirs = [], [], set()
    for src, rel in sorted(files, key=lambda x: str(x[1]).lower()):
        if "$" in str(src) or "$" in str(rel):
            raise ValueError(f"Unsupported dollar sign in packaged path: {src}")
        key = str(rel).casefold()
        if key in seen or key == "uninstall.exe":
            raise ValueError(f"Duplicate/reserved installer path: {rel}")
        seen.add(key)
        parent = rel.parent
        dest_dir = "$INSTDIR" + ("\\" + escape(windows_path(parent)) if parent != Path(".") else "")
        # Absolute source path permits arbitrary project locations.
        install += [f'  SetOutPath "{dest_dir}"', f'  File "{escape(windows_path(src.resolve()))}"']
        uninstall.append(f'  Delete "$INSTDIR\\{escape(windows_path(rel))}"')
        dirs.update(p for p in rel.parents if p != Path("."))
    for directory in sorted(dirs, key=lambda p: (-len(p.parts), str(p))):
        uninstall.append(f'  RMDir "$INSTDIR\\{escape(windows_path(directory))}"')
    out.mkdir(parents=True, exist_ok=True)
    (out/"install-files.nsh").write_text("\n".join(install)+"\n", encoding="utf-8-sig")
    (out/"uninstall-files.nsh").write_text("\n".join(uninstall)+"\n", encoding="utf-8-sig")
    (out/"register-types.nsh").write_text("\n".join(f'  WriteRegStr HKCU "${{APPKEY}}\\SupportedTypes" "{e}" ""' for e in TYPES)+"\n", encoding="utf-8-sig")
    with (out/"native-binary-hashes.txt").open("w", encoding="utf-8-sig") as f:
        for p in (exe, bins/"ffmpeg.exe", mpv):
            with p.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            f.write(f"{digest}  {p.name}\n")
    return len(files)

if __name__ == "__main__":
    try:
        total = generate(DIST, HERE, HERE/"release-notices")
        print(f"Prepared {total} files. Build is for private testing until release compliance is verified.")
    except (ValueError, OSError, struct.error) as exc:
        sys.exit(str(exc))
