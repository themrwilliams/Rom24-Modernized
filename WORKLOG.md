# Worklog

## Goals

- Migrate the codebase to C23 (currently pinned to `-std=gnu17`). Known
  blockers: the `bool` typedef in `merc.h`, and any remaining `()`
  declarations that rely on unspecified arguments.

## 2026-12-28: Warning-free build

All 41 `-Wall` warnings are fixed. None was hiding a visible gameplay bug.

- `affect_join`: replace an undefined double assignment with a plain average.
- Use bounded `snprintf` with adequate buffers in `say_spell`, `ban_site`,
  `do_socials` and `load_char_obj`. The last one builds a `gzip` command, and
  now also logs if decompression fails.
- `do_dump`: print sizes with `%zu`, since `size_t` is 64-bit.
- Correct misleading indentation in `show_string`, `affect_check`,
  `obj_cast_spell` and `spell_dispel_magic`.
- Add braces around ambiguous `else` blocks, use `socklen_t`, and remove unused
  variables. The compiled code was identical before and after this group.
- `violence_update` deliberately does not save `ch->next` before a fight: that
  mob may be killed and freed during the round.

Possible bug, not changed: in `do_put`, `put <item> pit` checks whether the
*container* can be taken, but `put all pit` checks the *item*, so the two give
items different decay timers.

## 2026-12-28: Run from a fresh checkout

- Rewrite `area/startup` in bash (it was `csh`). The default port (9000), log
  numbering, restart loop and `shutdown.txt` handling are unchanged. New: it
  runs from any directory, checks the port and that the server is built, creates
  missing data directories, and stops the server when it is stopped itself.
  `ROM_RESTART_DELAY` overrides the 15-second restart delay.
- Add the empty `player/`, `gods/` and `log/` directories the server expects,
  and ignore the files the server writes at runtime.

## 2026-12-28: Single Linux Makefile

- Remove `Makefile.linux`, `Makefile.normal` and `Makefile.solaris`;
  `src/Makefile` is now the only one.
- Use the conventional `CFLAGS`/`CPPFLAGS`/`LDFLAGS`/`LDLIBS` names in place of
  `C_FLAGS`, `L_FLAGS`, `PROF` and `NOCRYPT`. The old `NOCRYPT` switch is now
  `make CPPFLAGS=-DNOCRYPT`.
- Track header dependencies automatically, and add a `clean` target.

## 2026-12-28: Compile on modern 64-bit Linux

Goal: the smallest set of changes that gets the original source to build with a
current GCC (tested with GCC 16 on Ubuntu). No gameplay changes intended.

- **Makefile, Makefile.linux**
  - Pin `-std=gnu17`. Newer GCC defaults to C23, where `bool` is a keyword
    (clashing with the typedef in `merc.h`) and `()` means "no arguments".
    The `gnu` variant matters: strict modes don't define `unix`, which the
    source uses to select its platform code.
  - Link `-lcrypt` in the default Makefile, as `Makefile.linux` already did.
  - Make the objects depend on `merc.h` explicitly. The old `.c.o: merc.h`
    form is a suffix rule, whose prerequisites GNU make ignores.
- **merc.h**: replace the hand-written `unlink()`/`system()` declarations with
  `<stdlib.h>` and `<unistd.h>`.
- **comm.c**: remove the hand-written Linux system call prototypes, which
  conflict with the system headers.
- **tables.h**: define the structs before the `extern` arrays that use them.
- **db.c**: remove unused duplicate definitions of `note_list` and `note_free`
  (owned by `note.c` and `recycle.c`). GCC 10+ defaults to `-fno-common`, so
  duplicates are now link errors.
- **.gitignore**: ignore build output.
