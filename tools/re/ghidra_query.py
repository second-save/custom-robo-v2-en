"""Read-only query tool against the persistent Ghidra project work/ghidra/crv2."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ghidra_env import PROJECT_DIR, PROJECT_NAME, PROGRAM_NAME, start_pyghidra


def parse_addr(s: str) -> int:
    return int(s, 16) if s.lower().startswith("0x") else int(s, 16)


def decompile_func(prog, ifc, addr_int: int, monitor):
    space = prog.getAddressFactory().getDefaultAddressSpace()
    addr = space.getAddress(addr_int)
    fm = prog.getFunctionManager()
    fn = fm.getFunctionContaining(addr)
    if fn is None:
        # Try disassembling + creating function on the fly in read-only memory? Better report exact state
        print(f"=== No function containing 0x{addr_int:08X} ===")
        return
    print(f"=== Function {fn.getName()} @ 0x{fn.getEntryPoint().getOffset():08X} (size {fn.getBody().getNumAddresses()}) ===")
    res = ifc.decompileFunction(fn, 30, monitor)
    if res and res.decompileCompleted():
        print(res.getDecompiledFunction().getC())
    else:
        print(f"Decompile failed: {res.getErrorMessage() if res else 'unknown'}")


def show_xrefs(prog, addr_int: int):
    space = prog.getAddressFactory().getDefaultAddressSpace()
    addr = space.getAddress(addr_int)
    rm = prog.getReferenceManager()
    fm = prog.getFunctionManager()
    refs = list(rm.getReferencesTo(addr))
    print(f"=== Xrefs TO 0x{addr_int:08X} ({len(refs)}) ===")
    for r in refs:
        fa = r.getFromAddress()
        fn = fm.getFunctionContaining(fa)
        fn_str = f"{fn.getName()}@0x{fn.getEntryPoint().getOffset():08X}" if fn else "no_func"
        print(f"  0x{fa.getOffset():08X} ({fn_str}) [{r.getReferenceType()}]")


def show_disasm(prog, addr_int: int, count: int):
    space = prog.getAddressFactory().getDefaultAddressSpace()
    listing = prog.getListing()
    addr = space.getAddress(addr_int)
    it = listing.getCodeUnits(addr, True)
    print(f"=== Disasm @ 0x{addr_int:08X} ({count} units) ===")
    for _ in range(count):
        if not it.hasNext():
            break
        cu = it.next()
        print(f"  0x{cu.getAddress().getOffset():08X}: {cu}")


def list_funcs(prog, start_int: int, end_int: int):
    fm = prog.getFunctionManager()
    space = prog.getAddressFactory().getDefaultAddressSpace()
    it = fm.getFunctions(space.getAddress(start_int), True)
    print(f"=== Functions 0x{start_int:08X}..0x{end_int:08X} ===")
    for fn in it:
        ea = fn.getEntryPoint().getOffset()
        if ea > end_int:
            break
        print(f"  0x{ea:08X}  {fn.getBody().getNumAddresses():5d}B  {fn.getName()}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Query Custom Robo V2 Ghidra database.")
    ap.add_argument("--program", default=PROGRAM_NAME, help="Program view: crv2.z64 (default), crv2_b, or crv2_c")
    ap.add_argument("--decompile", help="Comma-separated hex addresses to decompile")
    ap.add_argument("--xrefs", help="Comma-separated hex addresses to list xrefs to")
    ap.add_argument("--disasm", help="ADDR:COUNT hex address and instruction count")
    ap.add_argument("--funcs", help="START:END hex address range")
    args = ap.parse_args()

    pyghidra = start_pyghidra()
    from ghidra.app.decompiler import DecompInterface
    from ghidra.util.task import ConsoleTaskMonitor

    monitor = ConsoleTaskMonitor()
    with pyghidra.open_project(PROJECT_DIR, PROJECT_NAME, create=False) as project:
        with pyghidra.program_context(project, f"/{args.program}") as prog:
            if args.decompile:
                ifc = DecompInterface()
                ifc.openProgram(prog)
                try:
                    for part in args.decompile.split(","):
                        decompile_func(prog, ifc, parse_addr(part.strip()), monitor)
                finally:
                    ifc.dispose()
            if args.xrefs:
                for part in args.xrefs.split(","):
                    show_xrefs(prog, parse_addr(part.strip()))
            if args.disasm:
                a, c = args.disasm.split(":")
                show_disasm(prog, parse_addr(a), int(c))
            if args.funcs:
                s, e = args.funcs.split(":")
                list_funcs(prog, parse_addr(s), parse_addr(e))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
