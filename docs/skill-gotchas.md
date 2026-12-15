# Skill gotchas

- `SKILL.md` (Step 0): the plugin's `hooks.json` calls bare `python`. On macOS without one, every tool call prints "python: command not found" and the guard silently never runs. Fix: link `~/.local/bin/python` to Python 3, then retest the canary.
- `pipeline.md` (Extract): a word like `なし` can be display text in one place and an internal key in another, in the same overlay. Translating the key made unnamed speakers keep the previous speaker's portrait. Compare unnamed-speaker boxes against the original game.

- `pipeline.md` (Extract): a slot is not "up to the next non-zero byte". The zero padding can hold an empty string with its own pointer; filling it made five building names show only their last letters. End each slot at the next referenced address, and test that every pointer to "" still reads "".
- `pipeline.md` (Extract): walking strings from NUL to NUL misses one that follows a table with no zero byte. Start from the references.
- `pipeline.md` (Extract): a lone digit string ("０") can be a base the code adds to. Translating the two-byte form to one byte froze the game.
- `pipeline.md` (Insert): rich-text readers may stop only at two NULs; write two after every relocated or exact-fit string.
- `graphics.md` (Survey): 3D stage textures sit in their own compressed blocks, outside the UI and field texture tables. Survey them too; signs and menu boards hide there.
- `emulator-qa.md` (Debug tool): a chapter jump leaves the campaign flag and unlocks unset, so endings and menus differ from real play. Set them before judging a screen a bug.

Append one line per gotcha (reference file, then the fact) so future sessions and repos keep it.

- `emulator-qa.md` (N64 / parallel_n64): `parallel_n64_libretro.dylib` returns false from `retro_unserialize()` until at least one `retro_run()` frame has initialized the core thread.
- `emulator-qa.md` (N64 / parallel_n64): Passing `parallel-n64-alt-map=enabled` maps all N64 buttons to distinct RetroPad IDs (`A=B(0)`, `B=Y(1)`, `L=SELECT(2)`, `Start=3`, `CD=A(8)`, `CU=X(9)`, `CL=L(10)`, `CR=R(11)`, `Z=L2(12)`, `R=R2(13)`).
- `emulator-qa.md` (N64 / parallel_n64): `RETRO_MEMORY_SYSTEM_RAM` stores RDRAM 32-bit word-swapped (`paddr ^ 3`) on little-endian hosts; byte-level reads/writes must XOR physical offsets by 3 to get big-endian N64 order.
