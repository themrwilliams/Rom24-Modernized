# Worklog

## Goals

- Migrate the codebase to C23 (currently pinned to `-std=gnu17`). Known
  blockers: the `bool` typedef in `merc.h`, and any remaining `()`
  declarations that rely on unspecified arguments.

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

Known follow-ups:

- 41 compiler warnings remain, including an undefined expression in
  `affect_join` (`handler.c`) and possible `sprintf` overflows.
- `area/startup` needs `csh`, and the `player/`, `gods/` and `log/` directories
  it and the server expect are not in the repository.
