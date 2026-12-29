# ROM 2.4, modernized

An updated version of the ROM 2.4b6 MUD server from 1998. It is written in C23
and runs on 64-bit Linux. This is a derivative of ROM 2.4, not an official ROM
release; see [License and credits](#license-and-credits).

- [Getting started](#getting-started)
  - [Where things are](#where-things-are)
- [Developer information](#developer-information)
  - [Quick reference](#quick-reference)
  - [Build variants](#build-variants)
  - [Testing](#testing)
  - [Debugging](#debugging)
  - [Code style](#code-style)
  - [Editor setup](#editor-setup)
  - [Working with strings](#working-with-strings)
- [License and credits](#license-and-credits)

## Getting started

1. Install GNU make, pkg-config, GCC 14 or later, and the libcrypt and GLib 2
   headers:

   | System | Command |
   |---|---|
   | Debian, Ubuntu | `apt install gcc make pkg-config libcrypt-dev libglib2.0-dev` |
   | Fedora | `dnf install gcc make pkgconf libxcrypt-devel glib2-devel` |

2. Build the server and start it:

   ```sh
   make
   make run                # or another port: make run PORT=4000
   ```

3. Connect from another terminal:

   ```sh
   telnet localhost 9000
   ```

`make run` starts `tools/startup`, which restarts the server if it crashes. To
stop it, press Ctrl-C, or type `shutdown` in the game as an immortal.

**Your first immortal:** create a character, reach level 2 and `quit`. In the
character's file in `var/player/`, change the `Levl` line to `Levl 60`, then log
in again.

### Where things are

Directories are sorted by who writes to them:

| Directory | Contents | Written by |
|---|---|---|
| `data/` | The world, help and socials in `area/`, and the songs | World builders |
| `var/` | Characters, notes, logs, bans, bug reports and crash dumps | The server |
| `src/` | The server | Developers |
| `tests/` | Tests, in Python | Developers |
| `tools/` | The startup script, and commands for gdb | Developers |
| `doc/` | Original ROM, Merc and Diku documentation and licenses | |
| `build/` | Everything that `make` creates | `make` |

The server only reads `data/`. Git ignores `var/`, so back it up yourself: it is
the only copy of everything that players have done.

## Developer information

[WORKLOG.md](WORKLOG.md) explains what has changed from the original and why.

### Quick reference

Run these at the top of the repository.

| Command | What it does |
|---|---|
| `make` | Build the server |
| `make run` | Build the server and start the game |
| `make test` | Run all the tests, in a few seconds |
| `make test T=pit` | Run only the tests with "pit" in their name |
| `make sanitize` | Run the tests on a build that finds memory errors |
| `make stress` | Play random games on that build for about a minute |
| `make stress SEED=5` | The same, repeating one game's random choices |
| `make debug` | Build a server that is easy to step through |
| `make gdb` | Build that server and open it in gdb |
| `make core` | Look at the last crash |
| `make format` | Format all the code |
| `make lint` | Check the format, and look for likely mistakes |
| `make hooks` | Check the format at every commit from now on |
| `make clean` | Delete everything that was built |

### Build variants

Each variant has its own directory in `build/`, so they do not overwrite each
other.

| Variant | Command | Server | When to use it |
|---|---|---|---|
| Normal | `make` | `build/normal/rom` | Running the game, and everyday work |
| Sanitize | `make sanitize`, `make stress` | `build/sanitize/rom` | Before you commit, and when something crashes or behaves oddly |
| Debug | `make debug`, `make gdb` | `build/debug/rom` | Stepping through code |

- **Normal** is optimized. If a C string function would overflow an array, it
  stops the server instead (`_FORTIFY_SOURCE`).
- **Sanitize** stops at the first use of freed memory or access outside an
  array, and shows where it happened. It also reports undefined behavior, and
  memory leaks at shutdown. On Fedora it needs `libasan` and `libubsan`.
- **Debug** is not optimized, so every line and variable is there in gdb.

To play on a variant yourself, start it from `var/`:

```sh
cd var
../build/sanitize/rom 4000
```

### Testing

The tests need Python 3.10 or later and nothing else. Each one starts a real
server in a temporary directory and plays through a socket, so your own
characters are never touched. A failed test shows the game session and the log.

- To add a test, copy a similar one in `tests/test_*.py`. `tests/harness.py`
  starts servers, creates characters and sends commands.
- Tests run the game 25 times faster than normal. If timing might matter, use
  `make test TEST_PULSE_MS=250` for normal speed.
- `make stress` picks up new commands, spells and areas by itself. If a game
  goes wrong, its log is saved in `build/sanitize/`. `STRESS_SECONDS=300` plays
  for longer.

A good routine is `make test` while you work, `make sanitize` before a commit,
and `make stress` after changes to combat, death, or anything that frees memory.

### Debugging

Debugging needs gdb. Which tool to start with:

| Problem | Start with |
|---|---|
| The server crashed | `make core` |
| You can make it crash | `make sanitize`, or play on the sanitize build |
| It does the wrong thing | `make gdb`, with a breakpoint |
| The log has a `BUG` line | `make gdb`, with `break-bugs` |

#### Stepping through the game

```
$ make gdb
(gdb) break do_smote
(gdb) run                      # port 9000; for another: run 4000
```

Connect, then type the command in the game. gdb stops there:

```
(gdb) backtrace                # how did it get here?
(gdb) pchar ch                 # who is doing this?
(gdb) next                     # run one line
(gdb) print argument
(gdb) continue
```

Press Ctrl-C to stop the game at any time. While it is stopped, it is stopped
for everyone who is connected.

These commands come from `tools/rom.gdb`, and also work on a core dump:

| Command | Shows |
|---|---|
| `players` | Everyone who is connected, and where they are |
| `pchar CH` | A character, such as `pchar ch` or `pchar ch->fighting` |
| `pobj OBJ` | An object |
| `proom ROOM` | A room with its people and objects, such as `proom ch->in_room` |
| `break-bugs` | Nothing yet: stops when the game logs a `BUG` while someone is connected |
| `help rom` | This list |

#### After a crash

`tools/startup` keeps the newest three core dumps in `var/`. `make core` opens
the last one and shows where it crashed.

- Do this before you rebuild. A dump only matches the server that made it.
- The server is optimized, so some variables show as `<optimized out>`.
- If there is no dump, your system may collect them itself, as Fedora does. Try
  `coredumpctl gdb`.
- Do not share dumps. They hold everything in memory, including password hashes.

#### In Neovim or Vim

Run `make debug`, then from the top of the repository:

```vim
:packadd termdebug
:Termdebug build/debug/rom
```

In the gdb window, type `source tools/rom.gdb`, and then use it as above. To
load the script every time in Neovim, add this to your configuration:

```lua
vim.g.termdebug_config = { command = { 'gdb', '-x', 'tools/rom.gdb' } }
```

### Code style

`make format` puts all the code in one style, close to ROM's own but with lines
of up to 140 columns. It needs clang-format 17 or later, and `make lint` also
needs clang-tidy. The style was written for version 21, and other versions may
format a few lines differently.

- `.clang-format` has the style. Between `/* clang-format off */` and
  `/* clang-format on */`, code stays as it is. Use that for tables and other
  code that is lined up by hand.
- `.clang-tidy` lists the checks that `make lint` runs, which takes up to a
  minute. If it is wrong about a line, put a `NOLINTNEXTLINE` comment above it.
- `make hooks` is optional. It makes git refuse commits of unformatted code, and
  never changes your files. `git commit --no-verify` skips it once, and
  `git config unset core.hooksPath` turns it off.

A few commits only changed the format. To make `git blame` skip them, run this
once:

```sh
git config blame.ignoreRevsFile .git-blame-ignore-revs
```

GitHub does that by itself. If you reformat a lot of code again, commit it
separately and add the commit to that file.

### Editor setup

`make` writes `build/compile_commands.json`, which tells clangd how each file is
compiled. Run `make` once after cloning, and again after `make clean`. If you
add a `.c` file, add it to `OBJECTS` in the `Makefile`.

`.editorconfig` sets the indentation: 4 columns, with 8-column tabs. Editors
that use clangd can also format code, and show some of the `make lint` checks as
you type.

### Working with strings

The code mixes old C string calls with newer helpers. That is history, not
design: the riskiest places were converted and the rest were left alone. In new
code, do not use `strcat`, `strcpy`, `strncat` or `sprintf`. Use these instead:

| To do this | Use |
|---|---|
| Send a formatted message to a player | `printf_to_char( ch, "You have %d gold.\n\r", n )` |
| Send fixed text | `send_to_char` |
| Write to the log | `log_printf`, or `log_string` for fixed text |
| Build text in pieces or in a loop | `GString`, as below |
| Format something small with a known maximum size | `snprintf( buf, sizeof(buf), ... )` |
| Keep a copy in a game structure | `str_dup`, and later `free_string` |

If the length depends on a list, a name or anything a player typed, use a
`GString`. It grows as needed:

```c
GString *out = g_string_new( NULL );

g_string_append( out, "Players:\n\r" );
for ( d = descriptor_list; d != NULL; d = d->next )
    if ( d->character != NULL )
        g_string_append_printf( out, "  %s\n\r", d->character->name );

page_to_char( out->str, ch );
g_string_free( out, true );
```

- Free every `GString`, also before an early `return`. `make sanitize` reports
  leaks, but only in code that the tests reach.
- Never use a player's text as the format. Write `"%s"` and pass the text, or a
  `%` in it is treated as a formatting code. `act` has the same problem with
  `$`, so pass the text as an argument and write `$t`.
- `sizeof(buf)` is only right for an array. For a `char *` parameter it is the
  size of the pointer.

Leave old calls alone if you are only passing through. If you change a function
anyway, convert all of it. `_FORTIFY_SOURCE` stops the server if most of the old
calls would overflow, but it is a safety net, not a reason to add more.

## License and credits

ROM is based on Merc, which is based on Diku. All three licenses apply. Read
them before you run a public server:

- [ROM license](doc/rom.license) and [credits](doc/rom.credits)
- [Merc license](doc/license.txt)
- [Diku license](doc/license.doc)

Among other things, they do not allow running the game for profit, and they
require the original credits to stay in the login screen and help files. The
original READMEs are in `doc/`: [Merc](doc/README.merc), [ROM](doc/README.rom)
and [version](doc/README.version).
