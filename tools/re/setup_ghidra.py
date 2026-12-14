"""Build or update the persistent Ghidra project work/ghidra/crv2 with all 13 Custom Robo V2 overlays.

Overlays are partitioned into 4 non-overlapping RAM views sharing boot_main (0x80025C00..0x80077590):
- crv2.z64: boot_main + ov1, ov5, ov6, ov7, ov11, ov8
- crv2_b:   boot_main + ov1, ov4
- crv2_c:   boot_main + ov2, ov10, ov9
- crv2_d:   boot_main + ov3, ov12
"""
import argparse
import shutil
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ghidra_env import PROJECT_DIR, PROJECT_NAME, ROM_PATH, start_pyghidra

BOOT_ROM_OFF = 0x001000
BOOT_ROM_END = 0x052990
BOOT_RAM_START = 0x80025C00
BOOT_SIZE = BOOT_ROM_END - BOOT_ROM_OFF
OV_TABLE_OFF = 0x04A210

VIEWS = {
    "crv2.z64": [1, 5, 6, 7, 11, 8],
    "crv2_b": [1, 4],
    "crv2_c": [2, 10, 9],
    "crv2_d": [3, 12],
}


def read_overlay_table(rom_bytes: bytes):
    ovs = []
    for idx in range(13):
        vals = struct.unpack_from(">9I", rom_bytes, OV_TABLE_OFF + idx * 0x24)
        ovs.append({
            "idx": idx,
            "rom_start": vals[0],
            "rom_end": vals[1],
            "ram_dest": vals[2],
            "text_start": vals[3],
            "text_end": vals[4],
            "data_start": vals[5],
            "data_end": vals[6],
            "bss_start": vals[7],
            "bss_end": vals[8],
        })
    return ovs


def build_view(pyghidra, project, prog_name: str, ov_indices: list[int], ovs: list[dict], rom_bytes: bytes):
    from ghidra.app.cmd.disassemble import DisassembleCommand
    from ghidra.program.database import ProgramDB
    from ghidra.program.model.address import AddressSet
    from ghidra.program.model.lang import LanguageID
    from ghidra.program.util import DefaultLanguageService
    from ghidra.util.task import ConsoleTaskMonitor
    from java.io import ByteArrayInputStream
    from java.lang import Object

    monitor = ConsoleTaskMonitor()
    root_folder = project.getProjectData().getRootFolder()
    if root_folder.getFile(prog_name) is None:
        lang = DefaultLanguageService.getLanguageService().getLanguage(LanguageID("MIPS:BE:64:64-32addr"))
        cspec = lang.getDefaultCompilerSpec()
        consumer = Object()
        prog = ProgramDB(prog_name, lang, cspec, consumer)
        tx = prog.startTransaction(f"Init {prog_name}")
        try:
            mem = prog.getMemory()
            space = prog.getAddressFactory().getDefaultAddressSpace()
            fbytes = mem.createFileBytes("crv2.z64", 0, len(rom_bytes), ByteArrayInputStream(rom_bytes), monitor)

            b_main = mem.createInitializedBlock("boot_main", space.getAddress(BOOT_RAM_START), fbytes, BOOT_ROM_OFF, BOOT_SIZE, False)
            b_main.setRead(True); b_main.setWrite(True); b_main.setExecute(True)
            prog.getSymbolTable().addExternalEntryPoint(space.getAddress(BOOT_RAM_START))

            used = AddressSet(space.getAddress(BOOT_RAM_START), space.getAddress(BOOT_RAM_START + BOOT_SIZE - 1))

            for idx in ov_indices:
                ov = ovs[idx]
                sz = ov["rom_end"] - ov["rom_start"]
                blk = mem.createInitializedBlock(f"ov{idx}", space.getAddress(ov["ram_dest"]), fbytes, ov["rom_start"], sz, False)
                blk.setRead(True); blk.setWrite(True); blk.setExecute(True)
                prog.getSymbolTable().addExternalEntryPoint(space.getAddress(ov["text_start"]))
                used.addRange(space.getAddress(ov["ram_dest"]), space.getAddress(ov["ram_dest"] + sz - 1))

            # Fill remaining RDRAM (up to 0x80300000) with uninitialized blocks around initialized blocks so all BSS/pointers resolve
            free_ram = AddressSet(space.getAddress(BOOT_RAM_START + BOOT_SIZE), space.getAddress(0x802FFFFF)).subtract(used)
            for i, rng in enumerate(free_ram.getAddressRanges()):
                ub = mem.createUninitializedBlock(f"ram_bss_{i}", rng.getMinAddress(), rng.getLength(), False)
                ub.setRead(True); ub.setWrite(True); ub.setExecute(False)

            prog.endTransaction(tx, True)
        except Exception:
            prog.endTransaction(tx, False)
            raise
        root_folder.createFile(prog_name, prog, monitor)
        prog.release(consumer)

    with pyghidra.program_context(project, f"/{prog_name}") as prog:
        space = prog.getAddressFactory().getDefaultAddressSpace()
        tx = prog.startTransaction(f"Seed & Analyze {prog_name}")
        try:
            DisassembleCommand(space.getAddress(BOOT_RAM_START), None, True).applyTo(prog, ConsoleTaskMonitor())
            DisassembleCommand(space.getAddress(0x800462C0), None, True).applyTo(prog, ConsoleTaskMonitor())
            for idx in ov_indices:
                DisassembleCommand(space.getAddress(ovs[idx]["text_start"]), None, True).applyTo(prog, ConsoleTaskMonitor())
            prog.endTransaction(tx, True)
        except Exception:
            prog.endTransaction(tx, False)
            raise
        pyghidra.analyze(prog, ConsoleTaskMonitor())
        prog.save("Analyzed", pyghidra.task_monitor())
        print(f"View {prog_name} (overlays {ov_indices}): {prog.getFunctionManager().getFunctionCount()} functions")


def main() -> int:
    ap = argparse.ArgumentParser(description="Create and auto-analyze Ghidra project for all Custom Robo V2 overlays.")
    ap.add_argument("--rebuild", action="store_true", help="Delete existing project and re-import from scratch")
    args = ap.parse_args()

    if not ROM_PATH.is_file():
        sys.exit(f"Missing ROM: {ROM_PATH}")

    PROJECT_DIR.mkdir(parents=True, exist_ok=True)
    if args.rebuild:
        shutil.rmtree(PROJECT_DIR / f"{PROJECT_NAME}.rep", ignore_errors=True)
        (PROJECT_DIR / f"{PROJECT_NAME}.gpr").unlink(missing_ok=True)

    rom_bytes = ROM_PATH.read_bytes()
    ovs = read_overlay_table(rom_bytes)

    pyghidra = start_pyghidra()
    with pyghidra.open_project(PROJECT_DIR, PROJECT_NAME, create=True) as project:
        for prog_name, ov_indices in VIEWS.items():
            build_view(pyghidra, project, prog_name, ov_indices, ovs, rom_bytes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
