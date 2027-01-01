"""Portable implementation inventory, independent of Git, the editor and build tools."""
import hashlib
from pathlib import Path, PurePosixPath
import re
import stat
import unicodedata


# Keep the boundary explicit. Project-specific importers may need more extensions.
_TEXT = set("""
.c .cc .cpp .cxx .m .mm .h .hh .hpp .hxx .inl .inc .ipp .cs .csproj .fs .fsproj
.rs .go .java .kt .kts .swift .dart .py .pyi .js .mjs .cjs .ts .tsx .jsx .vue .svelte
.css .scss .html .htm .xml .svg .json .json5 .jsonc .toml .ini .yaml .yml .cfg .conf
.csv .tsv .tiled-project .tmx .tmj .tsj .plist .properties .gradle .cmake .sh .ps1
.lua .luau .rb .hx .hxml .gml .yy .yyp .verse .gd .godot .tscn .tres .gdextension .gdshader
.gdshaderinc .gdignore .uid .import .uproject .uplugin .usf .ush .shader .shadergraph
.cginc .hlsl .hlsli .glsl .frag .vert .compute .wgsl .metal .fx .asmdef .asmref .asset
.unity .prefab .inputactions .meta .mat .controller .anim .overridecontroller .playable
.uxml .uss .yarn .ink .rpy .gltf .obj .mtl .sln .slnx .bat .cmd .shaderinc .vfx
""".split())
_BINARY = set("""
.uasset .umap .ubulk .uexp .scn .res .bytes .bin .dat .wasm .png .jpg .jpeg .webp
.bmp .tga .dds .tif .tiff .exr .psd .gif .wav .ogg .mp3 .flac .mp4 .webm .mov
.fbx .glb .blend .ttf .otf .woff .woff2
""".split())
_SKIP = set("""
.git .hg .svn .codex .idea .vs .vscode .venv .godot .gradle .cache .pytest_cache
.aws .ssh .game-dev __pycache__ node_modules vendor third_party thirdparty .next
binaries intermediate deriveddatacache saved library logs temp usersettings
dist build builds target bin obj .mono .import venv deriveddata
""".split())
_MANAGED = {
    "Start.html", "tools/gameflow.py", "tools/inventory.py", "tools/preferences.py",
    "tools/reader.html", "workflow/implementation.json", "workflow/progress.json",
}
_CATALOGS = ("docs/architecture/", "docs/development/", "docs/decisions/", "docs/topics/",
             "docs/planning/milestones/", "docs/planning/tasks/")
_LFS = re.compile(rb"version https://git-lfs.github.com/spec/v1\r?\noid sha256:([a-f0-9]{64})\r?\nsize [0-9]+(?:\r?\n)?")


def _ignored(name):
    parts = name.lower().split("/")
    return (any(p in _SKIP for p in parts)
            or parts[0] == "out" or name.startswith("docs/generated/")
            or "/config/local/" in "/" + name.lower().strip("/") + "/")


def _safe(name):
    return (isinstance(name, str) and not re.search(r'[\\:\x00-\x1f]', name)
            and all(part not in ("", ".", "..") for part in name.split("/")))


def tracked(name):
    """Match exact, project-relative POSIX path names in the portable file policy."""
    if not _safe(name) or name in _MANAGED or _ignored(name):
        return False
    path = PurePosixPath(name)
    leaf, ext = path.name.lower(), path.suffix.lower()
    if leaf.startswith(("._", ".env", "credentials.", "secrets.", "local.settings.")):
        return False
    if ext == ".ini" and (leaf == "defaultcrypto.ini" or leaf.startswith("user")):
        return False
    if ext == ".json" and name.startswith((*_CATALOGS, "reports/")):
        return False
    return ext in _TEXT or ext in _BINARY or leaf in {"cmakelists.txt", "makefile", "dockerfile"}


def _linked(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def fingerprint(path):
    """Stream SHA-256. Normalize CRLF for text, including across chunk boundaries."""
    path = Path(path)
    if _linked(path) or not path.is_file():
        raise ValueError(f"Expected regular file {path}")
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        block = stream.read(1024 * 1024)
        binary = path.suffix.lower() in _BINARY or b"\0" in block[:8192]
        if binary:
            pointer = _LFS.fullmatch(block)
            if pointer:
                # The pointer identifies a blob. An editor test still needs the actual asset.
                return pointer[1].decode("ascii")
        carry = b""
        while block:
            if binary:
                sha.update(block)
            else:
                block = carry + block
                carry = b"\r" if block.endswith(b"\r") else b""
                sha.update(block[:len(block)-len(carry)].replace(b"\r\n", b"\n"))
            block = stream.read(1024 * 1024)
        sha.update(carry)
    return sha.hexdigest()


def scan(root):
    """Include new files. Never follow links or silently swallow unreadable directories."""
    root = Path(root)
    if _linked(root) or not root.is_dir():
        raise ValueError("Use a real project directory")
    result, seen, pending = {}, set(), [root]
    while pending:
        for path in pending.pop().iterdir():
            name = path.relative_to(root).as_posix()
            if _ignored(name):
                continue
            if not _safe(name) or _linked(path):
                raise ValueError("Unsafe or linked implementation input " + name)
            if path.is_dir():
                pending.append(path)
            elif tracked(name):
                token = unicodedata.normalize("NFC", name).casefold()
                if token in seen:
                    raise ValueError("Nonportable duplicate file " + name)
                seen.add(token)
                result[name] = fingerprint(path)
    return dict(sorted(result.items()))
