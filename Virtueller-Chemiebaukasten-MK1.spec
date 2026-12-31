# PyInstaller-Bauplan: unter Windows eine einzelne exe ohne Konsole, auf dem Mac eine .app
import os
import sys

sys.path.insert(0, SPECPATH)
from chemiebaukasten import APP_NAME, DATEI_NAME, __version__

version = None
if sys.platform == "win32":
    from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct, StringTable,
                                                     VarFileInfo, VarStruct, VSVersionInfo)
    z = tuple(int(x) for x in __version__.split(".")) + (0,)
    version = VSVersionInfo(
        ffi=FixedFileInfo(filevers=z, prodvers=z, mask=0x3F, flags=0, OS=0x40004, fileType=1, subtype=0),
        kids=[StringFileInfo([StringTable("040704B0", [
            StringStruct("FileDescription", APP_NAME),
            StringStruct("FileVersion", __version__), StringStruct("ProductName", APP_NAME),
            StringStruct("ProductVersion", __version__), StringStruct("OriginalFilename", DATEI_NAME + ".exe")])]),
            VarFileInfo([VarStruct("Translation", [0x407, 1200])])])

a = Analysis(
    ["Virtueller-Chemiebaukasten-MK1.py"],
    pathex=[SPECPATH],
    datas=[("assets", "assets"), ("LIZENZEN.md", "."), ("lizenzen", "lizenzen")],
    hiddenimports=["chemiebaukasten.selbsttest", "moderngl", "moderngl.mgl", "_moderngl"],
    excludes=["tkinter", "matplotlib", "PIL", "scipy", "pytest", "IPython", "glcontext"],
)
pyz = PYZ(a.pure)
if sys.platform == "darwin":
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name=DATEI_NAME, console=False, upx=False)
    ordner = COLLECT(exe, a.binaries, a.datas, name=DATEI_NAME, upx=False)
    app = BUNDLE(ordner, name=DATEI_NAME + ".app", icon=os.path.join("assets", "icon.icns"), version=__version__,
                 bundle_identifier="de.chemiebaukasten.mk1",
                 info_plist={"CFBundleDisplayName": APP_NAME, "CFBundleShortVersionString": __version__,
                             "CFBundleVersion": __version__, "NSHighResolutionCapable": True,
                             "LSMinimumSystemVersion": "14.0", "NSRequiresAquaSystemAppearance": False,
                             "LSApplicationCategoryType": "public.app-category.education"})
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name=DATEI_NAME, console=False, upx=False,
              icon=os.path.join("assets", "icon.ico") if sys.platform == "win32" else None, version=version)
