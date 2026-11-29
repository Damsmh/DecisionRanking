from pathlib import Path

root = Path(SPECPATH).parent
icon = root / "build" / "decision-ranking.ico"
a = Analysis(
    [str(root / "scripts" / "windows_entry.py")],
    pathex=[str(root)],
    datas=[
        (str(icon), "assets"),
        (str(root / "assets" / "selector-chevron.svg"), "assets"),
        (str(root / "assets" / "material"), "assets/material"),
    ],
)

# Qt imports the unversioned ICU exports provided by Windows. Other tools on
# PATH may ship a same-named DLL with version-suffixed, incompatible exports.
a.binaries = [
    entry for entry in a.binaries
    if Path(entry[0]).name.lower() not in {"icu.dll", "icuuc.dll", "icuin.dll"}
    and not Path(entry[0]).name.lower().startswith("icudt")
]

exe = EXE(
    PYZ(a.pure),
    a.scripts,
    a.binaries,
    a.datas,
    name="DecisionRanking",
    console=False,
    icon=str(icon),
)
