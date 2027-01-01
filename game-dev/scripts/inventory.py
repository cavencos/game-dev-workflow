"""Portable implementation inventory, independent of Git, the editor and build tools."""
import hashlib
from pathlib import Path, PurePosixPath
import re
import stat
import unicodedata


# Suffixes select newline handling, never an allowlist of implementation formats.
# Unfamiliar inputs, including extensionless ones, retain their exact bytes.
_TEXT = set("""
.md .txt .c .cc .cpp .cxx .m .mm .h .hh .hpp .hxx .inl .inc .ipp .cs .csproj .fs .fsproj
.rs .go .java .kt .kts .swift .dart .py .pyi .js .mjs .cjs .ts .tsx .jsx .vue .svelte
.css .scss .html .htm .xml .svg .json .json5 .jsonc .toml .ini .yaml .yml .cfg .conf
.csv .tsv .tiled-project .tmx .tmj .tsj .plist .properties .gradle .cmake .sh .ps1
.lua .luau .rb .hx .hxml .gml .yy .yyp .verse .gd .godot .tscn .tres .gdextension .gdshader
.gdshaderinc .gdignore .uid .import .uproject .uplugin .usf .ush .shader .shadergraph
.cginc .hlsl .hlsli .glsl .frag .vert .compute .wgsl .metal .fx .asmdef .asmref .asset
.unity .prefab .inputactions .meta .mat .controller .anim .overridecontroller .playable
.uxml .uss .yarn .ink .rpy .gltf .mtl .sln .slnx .bat .cmd .shaderinc .vfx
.upluginmanifest .uprojectdirs .po .pot .locmanifest
""".split())
_TEXT_NAMES = {"cmakelists.txt", "makefile", "dockerfile"}
_SKIP = set("""
.git .hg .svn .codex .agents .idea .vs .vscode .venv .godot .gradle .cache .pytest_cache
.aws .ssh .game-dev __pycache__ node_modules .next
.mono .import venv deriveddata
""".split())
_OUTPUTS = set("""
binaries intermediate deriveddatacache saved library logs temp usersettings
dist builds target bin obj
""".split())
_ASSETS = {"assets", "content", "source", "src", "tests", "shaders"}
_LOCAL_SUFFIXES = (
    ".pyc", ".pyo", ".pyd", ".bundle", ".suo", ".user", ".vc.db", ".code-workspace",
    ".opensdf", ".log", ".p12", ".pfx", ".key", ".pem", ".mobileprovision", ".keystore", ".jks",
)
_MANAGED = {
    "Start.html", "tools/gameflow.py", "tools/inventory.py", "tools/preferences.py",
    "tools/reader.html", "tools/review_policy.py", "workflow/implementation.json",
    "workflow/progress.json", "workflow/upstream.json",
    "workflow/.lead.lock", ".gitignore", ".gitattributes", ".gitmodules",
}
_CATALOGS = ("docs/architecture/", "docs/development/", "docs/decisions/", "docs/topics/",
             "docs/planning/milestones/", "docs/planning/tasks/")
_LFS = re.compile(rb"version https://git-lfs.github.com/spec/v1\r?\noid sha256:([a-f0-9]{64})\r?\nsize [0-9]+(?:\r?\n)?")


def ignored_path(name, *, generated=None):
    parts = name.lower().split("/")
    # A nested Build can hold authored engine inputs. A folder under Content
    # named Saved (or an equivalent asset path) is not an editor output.
    if parts[0] in {"out", "build", "vendor", "third_party", "thirdparty"} or name.startswith(
            ("docs/generated/", "docs/research/")):
        return True
    authored = False
    for i, part in enumerate(parts):
        if part in _SKIP or part.endswith((".xcodeproj", ".xcworkspace")):
            return True
        output = not authored and part in _OUTPUTS if generated is None else generated(parts, i)
        if output:
            return True
        if part == "local" and i and parts[i - 1] == "config":
            return True
        authored = authored or part in _ASSETS
    return False


def _safe(name):
    return (isinstance(name, str) and not re.search(r'[\\:\x00-\x1f]', name)
            and all(part not in ("", ".", "..") for part in name.split("/")))


def tracked(name, *, ignored=ignored_path):
    """Match exact, project-relative POSIX path names in the portable file policy."""
    if not _safe(name) or name in _MANAGED or ignored(name):
        return False
    path = PurePosixPath(name)
    leaf, ext = path.name.lower(), path.suffix.lower()
    if leaf in {".ds_store", "thumbs.db", "desktop.ini", ".vsconfig", ".gitkeep",
                ".npmrc", ".netrc", "credentials", "secrets"}:
        return False
    if leaf in {".env", ".envrc"} or (leaf.startswith(".env.") and leaf != ".env.example"):
        return False
    if leaf.startswith(("._", "credentials.", "secrets.", "local.settings.")):
        return False
    if leaf.endswith(_LOCAL_SUFFIXES) or ".vcxproj" in leaf or leaf == "defaulteditorperprojectusersettings.ini.local":
        return False
    user_settings = len(path.parts) == 1 or path.parent.name.lower() == "config"
    if leaf == "defaultcrypto.ini" or (user_settings and ext == ".ini" and leaf.startswith("user")):
        return False
    if re.fullmatch(r"docs/planning/behavior/[A-Za-z][A-Za-z0-9_-]*\.json", name):
        return False
    if ext == ".json" and name.startswith((*_CATALOGS, "reports/")):
        return False
    # Keep root-level legacy reports, reference docs and dedicated evidence
    # separate. Plain-text inputs in game folders still need review.
    if ext in {".md", ".txt"} and leaf not in _TEXT_NAMES and (
            len(path.parts) == 1 or name.startswith(("docs/", "workflow/", "reports/"))):
        return False
    return True


def binary_asset(path):
    return path.suffix.lower() not in _TEXT and path.name.lower() not in _TEXT_NAMES


def linked(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def fingerprint(path):
    """Stream SHA-256. Normalize CRLF for text, including across chunk boundaries."""
    path = Path(path)
    if linked(path) or not path.is_file():
        raise ValueError(f"Expected regular file {path}")
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        block = stream.read(1024 * 1024)
        binary = binary_asset(path) or b"\0" in block[:8192]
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


def scan(root, *, ignored=ignored_path, tracked=tracked, start=None):
    """Scan all project inputs or a direct child with a project-specific path policy.

    Both predicates receive project-relative POSIX names. Never follow links or
    silently swallow unreadable directories.
    """
    root = Path(root)
    if linked(root) or not root.is_dir():
        raise ValueError("Use a real project directory")
    folder = root
    if start is not None:
        folder = root / start
        if folder.parent != root or not _safe(folder.name) or not folder.is_dir() or linked(folder):
            raise ValueError("Missing or linked project subdirectory " + str(start))
    result, seen, pending = {}, set(), [folder]
    while pending:
        for path in pending.pop().iterdir():
            name = path.relative_to(root).as_posix()
            if ignored(name):
                continue
            if not _safe(name) or linked(path):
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
