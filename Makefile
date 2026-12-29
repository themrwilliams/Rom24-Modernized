# ROM 2.4 - builds on 64-bit Linux with GNU make and GCC.

CC      = gcc
CLANG_FORMAT = clang-format
CLANG_TIDY   = clang-tidy
# Unused parameters are normal here: every command takes an argument. Fields left
# out of a table are zero.
WARNINGS = -Wall -Wextra -Wno-unused-parameter -Wno-missing-field-initializers \
           -Wmissing-prototypes -Wshadow -Wlogical-op
# _FORTIFY_SOURCE stops the server if a C string function would overflow an array.
# -fno-optimize-sibling-calls keeps backtraces complete, even with -O2.
CFLAGS  = -std=gnu23 $(WARNINGS) -O -g -fno-optimize-sibling-calls \
          -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3
LDLIBS  = -lcrypt $(shell pkg-config --libs glib-2.0)

GLIB_CFLAGS := $(shell pkg-config --cflags glib-2.0)

# Where object files and the server are built. Each variant has its own.
BUILD   = build/normal

OBJECTS = act_comm.o act_enter.o act_info.o act_move.o act_obj.o act_wiz.o \
          comm.o db.o fight.o handler.o healer.o interp.o lookup.o magic.o \
          music.o note.o recycle.o save.o skills.o special.o spells.o \
          tables.o update.o

O_FILES = $(addprefix $(BUILD)/,$(OBJECTS))

COMPILE = $(CC) $(CPPFLAGS) $(GLIB_CFLAGS) $(CFLAGS)

all: $(BUILD)/rom build/compile_commands.json

$(BUILD)/rom: $(O_FILES)
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $(O_FILES) $(LDLIBS)

# -MMD records which headers each object uses, so header edits trigger rebuilds.
$(BUILD)/%.o: src/%.c Makefile | $(BUILD)
	$(COMPILE) -MMD -MP -c -o $@ $<

$(BUILD):
	mkdir -p $@

# Tells editors that use clangd how each file is compiled. Only GCC knows
# -Wlogical-op.
build/compile_commands.json: Makefile | $(BUILD)
	@{ sep='['; for f in $(OBJECTS:%.o=src/%.c); do \
	    printf '%s\n{"directory": "%s", "file": "%s", "command": "%s"}' \
	        "$$sep" '$(CURDIR)' "$$f" '$(filter-out -Wlogical-op,$(COMPILE)) -c '"$$f"; sep=','; \
	done; printf '\n]\n'; } > $@

# Play the game. To use another port: make run PORT=4000
run: all
	@tools/startup $(PORT)

# Run the integration tests in tests/. To run some of them: make test T=pit
test: $(BUILD)/rom
	ROM_BIN=$(abspath $(BUILD)/rom) python3 tests/run.py $(T)

# The same tests, on a build that reports undefined behavior and memory errors.
SANITIZE = BUILD=build/sanitize \
           CFLAGS='-std=gnu23 $(WARNINGS) -O1 -g -fno-omit-frame-pointer \
           -fsanitize=address,undefined'

sanitize:
	$(MAKE) test $(SANITIZE)

# Random play on the same build, for about a minute. To repeat: make stress SEED=5
stress:
	$(MAKE) build/sanitize/rom $(SANITIZE)
	ROM_BIN=$(abspath build/sanitize/rom) python3 tests/stress.py $(SEED)

# A build that is easy to step through, because the compiler changes nothing.
debug:
	$(MAKE) build/debug/rom BUILD=build/debug CFLAGS='-std=gnu23 $(WARNINGS) -O0 -g3'

GDB = gdb -q -iex 'set debuginfod enabled off' -x tools/rom.gdb

# Debug the server. Type 'run' to start it, and 'help rom' for more commands.
gdb: debug
	$(GDB) build/debug/rom

# Look at the last crash of a server that was started with tools/startup.
core:
	@core=$$(ls -t var/core* 2>/dev/null | head -n 1); \
	if [ -z "$$core" ]; then \
	    echo "No core dump in var/. If your system collects them, try: coredumpctl gdb"; \
	    exit 1; \
	fi; \
	$(GDB) -ex backtrace build/normal/rom "$$core"

# Format all of the code, or only report what is not formatted.
C_FILES = $(wildcard src/*.[ch])

format:
	$(CLANG_FORMAT) -i $(C_FILES)

format-check:
	$(CLANG_FORMAT) --dry-run -Werror $(C_FILES)

# Look for likely mistakes, on all processors. .clang-tidy lists the checks.
lint: format-check build/compile_commands.json
	printf '%s\n' $(OBJECTS:%.o=src/%.c) | \
	    xargs -n 1 -P $$(nproc) $(CLANG_TIDY) -p build --quiet

# Refuse commits of unformatted code from now on. To undo it:
# git config unset core.hooksPath
hooks:
	git config core.hooksPath tools/hooks

clean:
	rm -rf build

.PHONY: all run test sanitize stress debug gdb core format format-check \
        lint hooks clean

-include $(O_FILES:.o=.d)
