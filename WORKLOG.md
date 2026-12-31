# Worklog

## 2026-12-31: Dead characters and changing lists

Freeing is already put off to the end of the pulse (2026-12-28, "Memory
checking"), so these were logic errors, not memory errors: code that carried on
with something it had just killed, and loops whose saved "next" entry died or
moved. Every loop over a list and every call that can kill, move or extract was
reviewed. The rules are in the comment above `extract_obj` in `handler.c`.

New, in `handler.c`:

- `people_in_room` and `next_person` loop over a copy of a room's people, and
  skip anyone who has died or left. A plain loop stops early when its saved
  next character leaves, or carries on in the room that character moved to (a
  dead player moves to the altar).
- `char_list_next` and `object_list_next` step through the lists of all
  characters and objects, and pass over extracted entries. The loops that can
  extract use them (the updates, `call lightning`, `earthquake`, `force all`)
  where each used to save the next entry and test `IS_VALID` itself.
- Affects work the same way. `free_affect` no longer frees: it marks the affect
  as removed, and `free_extracted` frees it at the end of the pulse.
  `affect_list_next` steps through a list of affects and passes over removed
  ones. Nothing removes a second affect from inside a loop yet, but an affect
  that is stripped along with another now can be, where it would have been a
  use of freed memory. `affect_strip`, the expiry loops and `free_char` use it.
- `extract_char` and `extract_obj` do nothing the second time. A second
  `extract_char` used to lower the mob's count again.
- Extracted things cannot come back: `char_to_room`, `obj_to_char`,
  `obj_to_room`, `obj_to_obj`, `set_fighting` and `add_follower` refuse them
  and log a bug. `damage`, `one_hit`, `multi_hit` and `obj_cast_spell` return
  quietly.

Fixed:

- `move_char`, `enter`: a follower's own follower could drag it a second step.
- `chain lightning`: when the bolt killed its caster it carried on in the room
  the caster woke up in. A mob caster would have crashed the server.
- `aggr_update`: when a victim died or fled, the remaining aggressive mobs were
  taken from the victim's new room.
- `mob_hit`: the area attack walked the list of all characters from the first
  one in the room, so it missed most of the mob's opponents. It now reaches all
  of them, which makes `area_attack` mobs more dangerous.
- `check_assist`, `holy word`, the breath spells, `brandish`, `order` and
  `purge` loop over a copy too.
- `demonfire` and `ray of truth` no longer curse or blind a victim who died or
  fled. `one_hit` skips weapon effects if the weapon is gone.
- Potions, pills and scrolls stop casting once the user, target or object is
  gone, and a scroll read at itself is not extracted twice.
- `enter`: a portal used up by a follower is not used or extracted again.
- `at`: do not sit the character back on furniture the command destroyed.
- `damage`: a kill no longer clears killer and thief bits on a mob, where they
  are other flags, and a player who dies by their own hand no longer loots a
  corpse at the altar.
- `cast`: no crash if the spell killed a mob caster.

Not changed: a player who dies is alive again at once, so code cannot tell
unless it compares rooms. A potion's later spells still land on a player its
first spell killed.

## 2026-12-29: Stricter compiler warnings

- Build with `-Wextra`, `-Wmissing-prototypes`, `-Wshadow` and `-Wlogical-op`,
  and fix everything they report. Unused parameters and fields left out of
  tables are still allowed. `WARNINGS` in the Makefile lists them all.
- Give `do_unread` the `argument` that every command is called with. It was
  missing, which is undefined behavior.
- A negative level now gives the damage spells their lowest damage. It used to
  count as a huge number and give the highest.

## 2026-12-29: Ethos on mob prototypes

- Mobs now take their ethos from their prototype, like their alignment. It is
  none for every mob, because area files cannot set it yet.
- Pets save their ethos only if it differs from their prototype's.

## 2026-12-29: Mob damage and experience modifiers

- Give mobs a damage and an experience modifier, from 0 to 200 percent. The
  first scales a mob's physical hits: weapons, punches, and skills such as kick
  and bash. Spells, breath, poison and magical weapon effects are not scaled.
  The second scales the experience for killing it. Immortals see them with
  `stat` and change them with `set char`. Players are not told.
- All mobs have 100 for now. Area files cannot set them yet.

## 2026-12-29: Ethos

- Give characters an ethos: lawful, neutral, chaotic or none. New players choose
  one after their alignment. Mobs and existing players have none. Immortals can
  see it with `stat` and change it with `set char`. Nothing uses it yet.
- `score` shows alignment as a word at all levels, and no longer as a number.

## 2026-12-29: Protected flags

- Make `flag` refuse the flags that its tables mark as not settable. It only
  refused to remove them, and adding `npc` to a player crashed the server.

## 2026-12-29: Flag tables

- Use the macros from `merc.h` in all flag tables and `race_table`, instead of
  letters.
- Rename the flag `noclangossip` to `noauction`, which is what it sets.
- Make `flag` prefer exact names. `light` set `lightning`, and `noclan` set
  `noclangossip`.

## 2026-12-29: Dead code

- Remove commented-out code, statements that can never run, and variables and
  struct fields that were set but never read.
- Skip unknown lines when loading a pet. The check for them could never run, so
  the rest of the line was read as other fields.
- Add the missing `off` field to `flag mob`, which its help already listed. The
  table of its flags was there, but unused.

## 2026-12-29: Code style

- Format all code with clang-format, in a style close to ROM's, but with lines of
  up to 140 columns. Tables and other code lined up by hand are marked, and keep
  their layout.
- Add `make format`, `make format-check` and `make lint`, and an optional
  pre-commit hook with `make hooks`.
- `.git-blame-ignore-revs` lists the commits that only changed the format.
- Fix `get_skill` reading before the start of `skill_table` when a dazed
  character fights with an exotic weapon. clang-tidy found it.

## 2026-12-29: No more type shorthands

- Prototypes spell out types such as `CHAR_DATA`, instead of using temporary
  macros such as `CD`.

## 2026-12-29: Content and state in separate directories

- `data/` holds what people write (areas, songs), and the server only reads it.
  `var/` holds what the server writes (characters, notes, logs, bans, dumps),
  and git ignores it. The server now runs in `var/`.
- `area/startup` is now `tools/startup`, and `make run` starts it.
- To update an older checkout, move `player/*` to `var/player/`, `area/*.not` to
  `var/notes/`, and `area/ban.txt`, `area/bugs.txt` and `area/typos.txt` to
  `var/`.

## 2026-12-29: Separate build directory

- `make` now runs at the top of the repository and writes everything to
  `build/`: `normal`, `sanitize`, `debug` and `compile_commands.json`. `src/`
  holds only source, and `rom.gdb` is in `tools/`.
- After updating an older checkout, delete the old build files in `src/`,
  above all `src/compile_commands.json`: clangd would prefer it to the new one.

## 2026-12-29: Fewer, clearer source files

- `spells.c` holds every spell, from `magic.c` and `magic2.c`. `magic.c` keeps
  casting and saving throws.
- Merged: `db2.c` into `db.c`, `const.c` into `tables.c`, `password.c` into
  `comm.c`, `scan.c` into `act_info.c`, `effects.c` into `handler.c`, and
  `ban.c` and `flags.c` into `act_wiz.c`.
- The tables in `tables.c` are in alphabetical order. Their entries are not
  reordered, because the order of many of them matters.
- The guides in `doc/` name the new files.

## 2026-12-28: String guidelines

- `README.md` says which string functions to use in new code, and when to convert
  old calls.

## 2026-12-28: No more tail_chain

- Remove `tail_chain`, an empty function called last in a few places to keep the
  debugger's backtrace right. GCC only drops callers from a backtrace at `-O2`
  and up. `-fno-optimize-sibling-calls` now prevents that everywhere.

## 2026-12-28: README.md

- `README.md` replaces the original READMEs, and covers building, testing and
  debugging. The originals are in `doc/`, because the ROM license requires them
  to stay. The Merc one has its original text again.

## 2026-12-28: Debugging

- `make debug` builds an unoptimized server in `src/debug-build`, and `make gdb`
  runs it in gdb with `src/rom.gdb`, which adds commands for looking at the game
  (`players`, `pchar`, `pobj`, `proom`, `break-bugs`).
- `area/startup` turns on core dumps and keeps the newest three. `make core` opens
  the last one. Dumps hold everything in memory, so do not share them.
- In Vim or Neovim, from `src`: `:packadd termdebug`, then
  `:Termdebug debug-build/rom`, then `source rom.gdb` in the gdb window.

## 2026-12-28: Editor support

- `make` writes `src/compile_commands.json`, so clangd knows the compiler flags.
  `make compile_commands.json` writes only that file.
- `src/.clangd` turns off one check that ROM's layout always sets off.
  `.editorconfig` sets the indentation and stops editors from trimming trailing
  spaces. `.clang-format` is for formatting new code, not whole files.
- Every header has an include guard and includes what it needs. Unused includes
  are gone. The compiled code did not change.
- `shutdown` by an invisible immortal used a message it had not set. If that was
  empty, `area/startup` restarted the server instead of stopping.

## 2026-12-28: Safe file writes

- Notes, bans and player files are written to a temporary file that replaces the
  old one only when it is complete (`save_file`, using GLib). A full disk or a
  crash could leave a cut-off notes or ban file before, and the server does not
  start with a broken notes file.
- Whoever posts or removes a note or changes a ban is told if it was not saved.
- Banning a site that was already banned used the old ban after freeing it.
- Switching into a mob whose last switched player lost their link leaked memory.

## 2026-12-28: Safer text formatting

- Chat, prompts, titles, notes, tells and log lines are now formatted without a
  size limit, or cut off safely at the end of the array. Use `printf_to_char`
  to send formatted text, `log_printf` to log it, and `bug_string` for bug
  reports that include names. `log_buf` is gone.
- The `%e` prompt code used memory it had not set in rooms with no exits. It now
  shows `none`, as intended.
- Long names could overflow the message logged for a death.
- The normal build uses `_FORTIFY_SOURCE`: the C library stops the server if one
  of the remaining `sprintf` or `strcat` calls would overflow its array.

## 2026-12-28: GLib hash tables

- The mob, object and room prototypes are looked up by vnum in GLib hash tables
  (`GHashTable`) instead of three hand-written ones.

## 2026-12-28: GLib strings

- The game now needs GLib 2, for its growing strings (`GString`). They replace
  ROM's `BUFFER`, which cut text off at 16 KB. Prefer `g_string_append_printf`
  to `sprintf` into a fixed array and then appending that.
- `show_string` sends pages straight from the text, not through a fixed array
  that longer text could overflow. A page is at most `MAX_PAGE` bytes even for
  players with paging off, as sending over 32,000 at once disconnects them.
- Tells saved for someone who is away are limited to `MAX_REPLAY` bytes.

## 2026-12-28: New songs for the jukebox

- Replace the lyrics in `area/music.txt`, which were from commercial songs, with
  sixteen original ones. The old ones are still in the git history.
- A missing `music.txt` no longer crashes the server at startup.

## 2026-12-28: More room for area text

- Raise `MAX_STRING`, the space for all text in the area files, from 1.4 MB to
  4 MB. It was 98% full. The error on running out now says what to change.

## 2026-12-28: Telnet go ahead

- Send the telnet "go ahead" signal after every in-game and "Hit Return" prompt,
  so that clients can tell a prompt from other text. Only players with a flag
  that immortals could set used to get it; `telnet_ga` is gone.
- Someone snooping no longer gets the other player's signals.

## 2026-12-28: No hostname lookups

- Players are identified by IP address only. Looking up the host name of each
  connection stopped the game until the lookup finished. `ban` therefore no
  longer matches names, only addresses such as `203.0.113.7` or `203.0.113.*`.
- `ban` with no `*` never matched anything, and with one at each end it compared
  the wrong way round. Both now work.

## 2026-12-28: Use the system allocator

- Replace ROM's allocator and the free lists in `recycle.c` with one function,
  `alloc_mem`, which returns zeroed memory to release with `free`. Freeing no
  longer needs the size, and the tests now check the same code that players run.
- Area text is still kept in one block with duplicates shared (`MAX_STRING`).
- `memory` shows the heap in use instead of permanent blocks, and `dump` no
  longer lists free structures.
- Notes loaded at boot can now be freed; they were never marked as valid.
- Freeing the same memory twice now stops the server, where ROM's allocator
  logged a message and carried on. Memory use is about the same.
- The stress test could leave players stuck at login, and new characters who
  chose too few skills always were. It now reconnects them.

## 2026-12-28: Stress test

- `make stress` runs `tests/stress.py`: several sessions of random play on the
  sanitizer build, about 60,000 commands each. The commands, spells, mobs,
  objects and rooms are read from the source and area files, so new ones are
  covered without changing it. One run reaches about 70% of the code.
- Problems are grouped by where they happen, and the server's log, including
  every command, is kept in `src/sanitize-build/stress-<seed>.log`.

Fixed, having been found by it:

- Typed text was used as a message template in `order`, `force` and the wiznet
  spam and log messages, so `$p` could crash the server. Any player could do it
  by repeating such a line while an immortal watched for spam. Use `$t` with
  the text as an argument to `act` and `wiznet`, whose third argument can now be
  any pointer. `string` replaces dollar signs, as names are put in templates.
- `farsight` with no direction read outside a table, and with one could use a
  missing room.
- Negative vnums read outside the mob, object and room tables.
- `string obj <object> ed` could write past the end of the command.
- `set obj` accepted values that are not a valid spell, liquid, attack or song,
  and the next save or look could crash. `set char` accepted negative gold.
- `affect_to_char` and `affect_to_obj` marked the wrong copy as valid, so most
  spell effects were never freed. Also fix leaks in `whois`, `owhere`, `clone`
  and abandoned character creation.

## 2026-12-28: Faster tests

- The tests spent nearly all their time waiting for the game's 250 ms pulse.
  The server now reads `ROM_PULSE_MS`, and the tests set it to 10, so they play
  the same game about 25 times faster. Normal play is unchanged.
- A test that measures real time sets `pulse_ms = NORMAL_PULSE_MS`. To run every
  test at normal speed: `make test TEST_PULSE_MS=250`.
- The full-disk test could read `/dev/full` until memory ran out if saving was
  broken. It now checks for a real file first.

## 2026-12-28: Fix gate and assisting mobs

- `gate` cast on your own pet no longer sends the pet to the temple.
- `check_assist`: mobs joining a fight searched the wrong list for a target, and
  often found none. They now pick evenly from the group they are fighting, so
  groups of mobs that help each other are more dangerous than before.

## 2026-12-28: Remove outdated internals

- Remove `fpReserve`, which held a file open in case the system ran out.
- Remove loading of `.gz` player files, the only use of a shell command.
- Remove the `gods/` directory. The game wrote a summary of each immortal there
  on every save, but never read it.
- Remove the `rent` command and the name rules protecting "Alander".

## 2026-12-28: Safer saving

- Saving no longer crashes the server when a file cannot be opened. A failed
  write, such as on a full disk, no longer replaces the player file; the player
  is told instead. `save_char_obj` returns whether it worked.
- The same crash is fixed in `save_bans` and `dump`.

## 2026-12-28: Memory checking

- `make sanitize` now also uses AddressSanitizer. It is built with
  `SYSTEM_MALLOC`, which replaces ROM's allocator and free lists with plain
  `malloc` and `free`, as they hide memory errors. The normal build still uses
  ROM's own.
- `extract_char` and `extract_obj` no longer free anything. They remove the
  character or object from the game, and `free_extracted` frees it at the end of
  the pulse. A lot of code uses a victim after killing it, or loops over a list
  whose next entry may have been extracted. Such loops can test `IS_VALID`.
- Fix uses of freed memory: every kill, commands that close their own
  connection (`quit`, `shutdown`, `reboot`), and players at shutdown.
- Fix leaks: the material of every mob and object, strings when loading a
  character, and long output abandoned part way.
- Fix the size `show_string` passes to `free_mem`.
- Fix moving to or from the two stock rooms with terrain type -1 (1221 and
  7426), which read outside the movement cost table.
- Fix `quit` when another login for the same character is in progress.

## 2026-12-28: Password hashing

- Hash passwords with yescrypt and a random salt, in the new `password.c`. The
  old DES hash ignored everything after the 8th character. Each check takes
  about 12 ms, during which the game pauses.
- There is no conversion from old hashes, as there are no existing players.

## 2026-12-28: Spell and skill lists

- Build each entry of `spells` and `skills` in a small bounded buffer. The old
  one could not overflow in practice, but the sanitizer build warned about it.

## 2026-12-28: Remove aliases and prefixes

- Remove the `alias`, `unalias` and `prefix` commands, `alias.c`, the alias help
  entry and the related character fields. MUD clients do this better.
- Aliases in existing player files are skipped, with one `Fread_char: no match`
  in the log for each, and disappear at the next save.

## 2026-12-28: Integration tests

- Add `tests/`, which plays a real server over a socket. Each test gets its own
  server in a temporary directory. Needs only Python's standard library.
- `make test` runs everything; `make test T=pit` runs tests whose names contain
  "pit". `make sanitize` runs them on a build that reports undefined behavior.
- Tests also fail if the server crashes or logs an unexpected `BUG`.
- To add one, write a method in a `GameTest` class; see `tests/test_world.py`.
  `Client.run` returns once the commands sent have finished, so tests should
  not need to sleep.
- Remove the 12 second delay after `save`. It protected 1990s disks from spam.

## 2026-12-28: Fix donation pit timers and pet positions

- `do_put`: `put all pit` checked whether the item could be taken, not the pit,
  so it never set a decay timer. Donations made that way stayed forever, and
  taking a temporary item back out made it permanent. It now matches
  `put <item> pit`.
- `fwrite_pet`: an assignment where a comparison was meant made a pet stand up
  every time its owner was saved.

## 2026-12-28: Drop legacy formats

- Remove the `#MOBOLD` and `#OBJOLD` area loaders and all code for old-format
  mobs and objects. No stock area used them. `create_object` no longer takes a
  level, and neither does `load obj`: it only ever affected old-format objects.
- Remove conversion of older player files, and the old names for their fields.
  Files with a version below 5 are now refused at login and left untouched,
  since playing them would overwrite them with bad data. The version is
  `PFILE_VERSION` in `save.c`.
- Remove `NOCRYPT`, which stored passwords in plain text.
- Remove `trad.txt`, `port.txt` and `sites.txt`, and update the build steps in
  `README`. License and credits files are unchanged.

Checked by loading and saving one player file (nested and enchanted objects, a
pet, an alias, affects) with the old and new servers: the results were identical.

Kept: the "old format" limits in `reset_area`, which several stock areas use.

## 2026-12-28: Remove legacy leftovers

- Replace `TRUE`/`FALSE` with `true`/`false`, `sh_int` with `short`, and the
  `DECLARE_DO_FUN`, `DECLARE_SPEC_FUN` and `DECLARE_SPELL_FUN` macros with plain
  declarations (`DO_FUN do_look;`). No change to the compiled code. Snippets
  written for stock ROM will need the same replacements.
- Remove code nothing used: 11 functions, 7 prototypes with no function behind
  them, a few globals, and the unfinished mob memory system. Every remaining
  function compiles to the same code, apart from field offsets in `char_data`.
- Use the system's `<arpa/telnet.h>` instead of a bundled copy, and
  `O_NONBLOCK` instead of `FNDELAY`. Drop unneeded includes, `register`, and the
  `_filbuf` declarations.

## 2026-12-28: Fix undefined behavior

- `alloc_mem` and `free_mem`: widen the marker before each block from 4 to 8
  bytes, so the memory handed out is aligned for pointers. The largest request
  in the game (a 32000-byte output buffer) still fits the largest block.
- `print_flags`: use an unsigned shift for bit 31. No change to compiled code.

A longer `-fsanitize=undefined` session now reports nothing.

Not changed: `show_string` frees the paging buffer with a size one byte smaller
than it was allocated with. At certain lengths the block is recycled as a
smaller one, which wastes memory but is otherwise harmless.

## 2026-12-28: Migrate to C23

The build now uses `-std=gnu23`, which needs GCC 14 or later. `gnu` is still
used because the code relies on POSIX and BSD functions. One commit per step:

- Remove code for platforms other than Linux, and the alternative `OLD_RAND`
  generator. `NOCRYPT` is kept. No change to the compiled code.
- Replace the `args()` macro for pre-ANSI compilers with ordinary prototypes,
  and `()` with `( void )`. Also drop the prototype for `act()`, which only
  exists as a macro. No change to the compiled code.
- Replace the `unsigned char` typedef with the real `bool`. `TRUE` and `FALSE`
  remain as names for `true` and `false`. Every store to a `bool` was checked;
  only `is_clan` stored anything but 0 or 1, and it now compares explicitly.
- Switch to `-std=gnu23`. The only change to the compiled code is that `atoi`
  calls glibc's C23 version of `strtol`, which acts the same in base 10.

A test session with `-fsanitize=undefined` found no `bool` problems, but did
find older issues, harmless on x86-64 (fixed in the entry above):

- Memory from the game's allocator can be misaligned for pointers (seen in
  `show_list_to_char`, `act_info.c`).
- `save.c:52` shifts 1 into the sign bit of an `int`.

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
