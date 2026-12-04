# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Chronicles of Tindirin one-click desktop bundle."""

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve().parent
FRONTEND_PUBLIC = ROOT / "frontend" / ".output" / "public"

datas = [
    (str(ROOT / "twenty" / "schema_sqlite.sql"), "twenty"),
    (str(ROOT / "twenty" / "schema.sql"), "twenty"),
]

if FRONTEND_PUBLIC.is_dir():
    datas.append((str(FRONTEND_PUBLIC), "frontend/.output/public"))

# Include certifi/ssl roots cleanly if bundled
datas += collect_data_files("certifi")

hiddenimports = (
    collect_submodules("uvicorn")
    + collect_submodules("langchain_openai")
    + collect_submodules("langgraph")
)

a = Analysis(
    [str(ROOT / "launcher.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "tests", "tkinter"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ChroniclesOfTindirin",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="ChroniclesOfTindirin",
)
