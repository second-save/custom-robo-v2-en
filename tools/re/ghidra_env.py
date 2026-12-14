"""Shared PyGhidra bootstrap for Custom Robo V2 RE scripts."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT_DIR = ROOT / "work" / "ghidra"
PROJECT_NAME = "crv2"
PROGRAM_NAME = "crv2.z64"
ROM_PATH = ROOT / "rom" / "crv2.z64"


def start_pyghidra():
    os.environ.setdefault("GHIDRA_INSTALL_DIR", "/opt/homebrew/opt/ghidra/libexec")
    if not os.environ.get("JAVA_HOME"):
        jdk25 = "/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home"
        jdk21 = "/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home"
        if os.path.isdir(jdk25):
            os.environ["JAVA_HOME"] = jdk25
        elif os.path.isdir(jdk21):
            os.environ["JAVA_HOME"] = jdk21
    import pyghidra
    pyghidra.start()
    return pyghidra
