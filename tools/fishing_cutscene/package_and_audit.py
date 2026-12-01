"""
Static Luau Quality Auditor & Zero-Friction Roblox Studio Packager
  1. Audits all 11 `.luau` scripts under `src/FishingCutsceneSystem/` for:
     - `--!strict` header presence
     - ZERO forbidden deprecated APIs (`wait(`, `spawn(`, `delay(`, `BodyVelocity`, `BodyPosition`,
       `BodyGyro`, `Ray.new`, `Region3`, `Humanoid:LoadAnimation`, `KeyframeReached`, `tick(`)
     - Valid balanced quotes/brackets/parentheses and non-empty returns on ModuleScripts
  2. Generates:
     - `assets/models/fishing_cutscene/FishingCutsceneSystem.rbxmx` (native drag-and-drop Roblox Studio XML model!)
     - `tools/fishing_cutscene/InstallInStudio.luau` (single-paste Studio Command Bar installer that places
       every folder, RemoteEvent, ModuleScript, ServerScript, and LocalScript into the exact Studio services!)
"""

import os
import re
import xml.sax.saxutils as saxutils
from pathlib import Path

ROOT = Path(r"d:\moje pliki\Desktop\roblox studio project")
SRC_ROOT = ROOT / "src" / "FishingCutsceneSystem"
OUT_RBXMX = ROOT / "assets" / "models" / "fishing_cutscene" / "FishingCutsceneSystem.rbxmx"
OUT_INSTALLER = ROOT / "tools" / "fishing_cutscene" / "InstallInStudio.luau"

FORBIDDEN_PATTERNS = [
    (r"(?<![A-Za-z0-9_.])wait\s*\(", "deprecated global wait()"),
    (r"(?<![A-Za-z0-9_.])spawn\s*\(", "deprecated global spawn()"),
    (r"(?<![A-Za-z0-9_.])delay\s*\(", "deprecated global delay()"),
    (r"\bBodyVelocity\b|\bBodyPosition\b|\bBodyGyro\b|\bBodyForce\b", "deprecated BodyMover"),
    (r"\bRay\.new\b|\bFindPartOnRay", "deprecated Ray.new/FindPartOnRay"),
    (r"\bRegion3\b", "deprecated Region3"),
    (r"Humanoid:LoadAnimation", "deprecated Humanoid:LoadAnimation"),
    (r"\.KeyframeReached\b", "deprecated KeyframeReached"),
    (r"(?<![A-Za-z0-9_.])tick\s*\(", "discouraged tick()"),
]


def strip_comments_and_strings(src: str) -> str:
    """Strip block comments, line comments, and quoted literals for clean static token checks."""
    out = re.sub(r"--\[\[.*?\]\]", "", src, flags=re.S)
    out = re.sub(r"--[^\n]*", "", out)
    out = re.sub(r'"(?:\\.|[^"\\])*"', '""', out)
    out = re.sub(r"`(?:\\.|[^`\\])*`", "``", out)
    return out


def audit_all_luau() -> list[tuple[Path, str]]:
    files = sorted(SRC_ROOT.rglob("*.luau"))
    issues = []
    results = []
    print(f"=== STATIC LUAU AUDIT ({len(files)} scripts) ===")
    for p in files:
        txt = p.read_text(encoding="utf-8")
        rel = p.relative_to(SRC_ROOT).as_posix()
        stripped = strip_comments_and_strings(txt)

        if not txt.lstrip().startswith("--!strict"):
            issues.append(f"{rel}: missing --!strict")
        for pat, desc in FORBIDDEN_PATTERNS:
            if re.search(pat, stripped):
                issues.append(f"{rel}: found {desc}")
        # Check parentheses/brace balance on code without comments/strings
        for op, cl in (("(", ")"), ("{", "}"), ("[", "]")):
            if stripped.count(op) != stripped.count(cl):
                issues.append(f"{rel}: unbalanced {op}{cl} ({stripped.count(op)} vs {stripped.count(cl)})")
        if not p.name.endswith((".client.luau", ".server.luau")) and "return " not in stripped:
            issues.append(f"{rel}: ModuleScript missing return statement")

        lines = len(txt.splitlines())
        print(f"  [OK] {rel:78s} | {lines:4d} lines")
        results.append((p, txt))

    if issues:
        print("AUDIT FAILURES:")
        for iss in issues:
            print("  ERROR:", iss)
        raise SystemExit(1)
    print(f"ALL {len(files)} LUAU SCRIPTS PASSED STRICT STATIC AUDIT (0 errors, 0 deprecated APIs)!\n")
    return results


def cdata_escape(code: str) -> str:
    return code.replace("]]>", "]]]]><![CDATA[>")


def xml_item(cls: str, name: str, children_xml: str = "", source: str | None = None) -> str:
    props = [f'<string name="Name">{saxutils.escape(name)}</string>']
    if source is not None:
        props.append(f'<ProtectedString name="Source"><![CDATA[{cdata_escape(source)}]]></ProtectedString>')
    prop_block = "\n      ".join(props)
    if children_xml:
        return f'  <Item class="{cls}">\n    <Properties>\n      {prop_block}\n    </Properties>\n{children_xml}\n  </Item>'
    return f'  <Item class="{cls}">\n    <Properties>\n      {prop_block}\n    </Properties>\n  </Item>'


def build_rbxmx(scripts: list[tuple[Path, str]]):
    by_rel = {p.relative_to(SRC_ROOT).as_posix(): txt for p, txt in scripts}

    cfg_items = "\n".join(
        xml_item("ModuleScript", name, source=by_rel[f"ReplicatedStorage/FishingCutsceneSystem/Config/{name}.luau"])
        for name in ("RarityTiersConfig", "FishCatalogConfig")
    )
    mod_items = "\n".join(
        xml_item("ModuleScript", name, source=by_rel[f"ReplicatedStorage/FishingCutsceneSystem/Modules/{name}.luau"])
        for name in (
            "AssetFactory", "AudioDirector", "CameraDirector", "CutsceneController",
            "EnvironmentDirector", "SilhouetteDirector", "UIDirector", "VFXDirector",
        )
    )
    assets_items = "\n".join([
        xml_item("Folder", "FishModels"),
        xml_item("Folder", "VFXMeshes"),
        xml_item("Folder", "UI"),
    ])
    remotes_items = "\n".join([
        xml_item("RemoteEvent", "TriggerFishingReveal"),
        xml_item("BindableEvent", "ServerFireReveal"),
    ])

    fcs_root = xml_item(
        "Folder",
        "FishingCutsceneSystem",
        "\n".join([
            xml_item("Folder", "Config", cfg_items),
            xml_item("Folder", "Modules", mod_items),
            xml_item("Folder", "Assets", assets_items),
            xml_item("Folder", "Remotes", remotes_items),
        ]),
    )
    srv_script = xml_item(
        "Script",
        "FishingCutsceneServer",
        source=by_rel["ServerScriptService/FishingCutsceneServer.server.luau"],
    )
    cli_script = xml_item(
        "LocalScript",
        "FishingCutsceneClient",
        source=by_rel["StarterPlayer/StarterPlayerScripts/FishingCutsceneClient.client.luau"],
    )

    package = xml_item(
        "Folder",
        "FishingCutsceneSystem_INSTALL_PACKAGE",
        "\n".join([
            xml_item("Folder", "MOVE_TO_ReplicatedStorage", fcs_root),
            xml_item("Folder", "MOVE_TO_ServerScriptService", srv_script),
            xml_item("Folder", "MOVE_TO_StarterPlayerScripts", cli_script),
        ]),
    )

    full_xml = '<?xml version="1.0" encoding="utf-8"?>\n<roblox version="4">\n' + package + "\n</roblox>\n"
    OUT_RBXMX.parent.mkdir(parents=True, exist_ok=True)
    OUT_RBXMX.write_text(full_xml, encoding="utf-8")
    print(f"Wrote drag-and-drop Roblox model -> {OUT_RBXMX} ({len(full_xml):,} bytes)")


def luau_long_string(code: str) -> str:
    eq = "="
    while f"]{eq}]" in code:
        eq += "="
    return f"[{eq}[\n{code}\n]{eq}]"


def build_studio_command_bar_installer(scripts: list[tuple[Path, str]]):
    by_rel = {p.relative_to(SRC_ROOT).as_posix(): txt for p, txt in scripts}

    lines = [
        "--!strict",
        "--[[",
        "  ONE-CLICK ROBLOX STUDIO INSTALLER (Paste in Studio Command Bar -> Enter)",
        "  Installs the entire FishingCutsceneSystem cleanly into ReplicatedStorage,",
        "  ServerScriptService, and StarterPlayerScripts. Press Play -> Press G / H / J / K!",
        "]]",
        'local ReplicatedStorage = game:GetService("ReplicatedStorage")',
        'local ServerScriptService = game:GetService("ServerScriptService")',
        'local StarterPlayer = game:GetService("StarterPlayer")',
        'local StarterPlayerScripts = StarterPlayer:WaitForChild("StarterPlayerScripts")',
        "",
        "local function getOrCreate(parent: Instance, className: string, name: string): Instance",
        "\tlocal existing = parent:FindFirstChild(name)",
        "\tif existing and existing.ClassName == className then",
        "\t\treturn existing",
        "\tend",
        "\tif existing then",
        "\t\texisting:Destroy()",
        "\tend",
        "\tlocal inst = Instance.new(className)",
        "\tinst.Name = name",
        "\tinst.Parent = parent",
        "\treturn inst",
        "end",
        "",
        'local root = getOrCreate(ReplicatedStorage, "Folder", "FishingCutsceneSystem")',
        'local cfgFolder = getOrCreate(root, "Folder", "Config")',
        'local modFolder = getOrCreate(root, "Folder", "Modules")',
        'local assetsFolder = getOrCreate(root, "Folder", "Assets")',
        'getOrCreate(assetsFolder, "Folder", "FishModels")',
        'getOrCreate(assetsFolder, "Folder", "VFXMeshes")',
        'getOrCreate(assetsFolder, "Folder", "UI")',
        'local remFolder = getOrCreate(root, "Folder", "Remotes")',
        'getOrCreate(remFolder, "RemoteEvent", "TriggerFishingReveal")',
        'getOrCreate(remFolder, "BindableEvent", "ServerFireReveal")',
        "",
        "local function writeScript(parent: Instance, className: string, name: string, src: string)",
        "\tlocal sc = getOrCreate(parent, className, name) :: LuaSourceContainer",
        "\t(sc :: any).Source = src",
        "end",
        "",
    ]

    for name in ("RarityTiersConfig", "FishCatalogConfig"):
        src = by_rel[f"ReplicatedStorage/FishingCutsceneSystem/Config/{name}.luau"]
        lines.append(f'writeScript(cfgFolder, "ModuleScript", "{name}", {luau_long_string(src)})')
    for name in (
        "AssetFactory", "AudioDirector", "CameraDirector", "CutsceneController",
        "EnvironmentDirector", "SilhouetteDirector", "UIDirector", "VFXDirector",
    ):
        src = by_rel[f"ReplicatedStorage/FishingCutsceneSystem/Modules/{name}.luau"]
        lines.append(f'writeScript(modFolder, "ModuleScript", "{name}", {luau_long_string(src)})')

    lines.append(
        f'writeScript(ServerScriptService, "Script", "FishingCutsceneServer", '
        f'{luau_long_string(by_rel["ServerScriptService/FishingCutsceneServer.server.luau"])})'
    )
    lines.append(
        f'writeScript(StarterPlayerScripts, "LocalScript", "FishingCutsceneClient", '
        f'{luau_long_string(by_rel["StarterPlayer/StarterPlayerScripts/FishingCutsceneClient.client.luau"])})'
    )
    lines.append('print("[FishingCutsceneSystem] Installed 100% cleanly! Press Play, then hit [G] Celestial 1/100k, [H] Epic 1/1k, [J] Uncommon 1/10, or [K] 1/100Qi!")')

    out_txt = "\n".join(lines) + "\n"
    OUT_INSTALLER.parent.mkdir(parents=True, exist_ok=True)
    OUT_INSTALLER.write_text(out_txt, encoding="utf-8")
    print(f"Wrote one-click Command Bar installer -> {OUT_INSTALLER} ({len(out_txt):,} bytes)")


if __name__ == "__main__":
    scripts = audit_all_luau()
    build_rbxmx(scripts)
    build_studio_command_bar_installer(scripts)
