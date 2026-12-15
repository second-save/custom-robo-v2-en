# Skill gotchas

- `SKILL.md` (Step 0): the plugin's `hooks.json` calls bare `python`. On macOS without one, every tool call prints "python: command not found" and the guard silently never runs. Fix: link `~/.local/bin/python` to Python 3, then retest the canary.
- `pipeline.md` (Extract): a word like `なし` can be display text in one place and an internal key in another, in the same overlay. Translating the key made unnamed speakers keep the previous speaker's portrait. Compare unnamed-speaker boxes against the original game.

Append one line per gotcha (reference file, then the fact) so future sessions and repos keep it.

- `emulator-qa.md` (N64 / parallel_n64): `parallel_n64_libretro.dylib` returns false from `retro_unserialize()` until at least one `retro_run()` frame has initialized the core thread.
- `emulator-qa.md` (N64 / parallel_n64): Passing `parallel-n64-alt-map=enabled` maps all N64 buttons to distinct RetroPad IDs (`A=B(0)`, `B=Y(1)`, `L=SELECT(2)`, `Start=3`, `CD=A(8)`, `CU=X(9)`, `CL=L(10)`, `CR=R(11)`, `Z=L2(12)`, `R=R2(13)`).
- `emulator-qa.md` (N64 / parallel_n64): `RETRO_MEMORY_SYSTEM_RAM` stores RDRAM 32-bit word-swapped (`paddr ^ 3`) on little-endian hosts; byte-level reads/writes must XOR physical offsets by 3 to get big-endian N64 order.
