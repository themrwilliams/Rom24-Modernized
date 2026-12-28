# ROM 2.4 - builds on 64-bit Linux with GNU make and GCC.

CC      = gcc
# _FORTIFY_SOURCE stops the server if a C string function would overflow an array.
# -fno-optimize-sibling-calls keeps backtraces complete, even with -O2.
CFLAGS  = -std=gnu23 -Wall -O -g -fno-optimize-sibling-calls \
          -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3
LDLIBS  = -lcrypt $(shell pkg-config --libs glib-2.0)

GLIB_CFLAGS := $(shell pkg-config --cflags glib-2.0)

# Where object files and the server are built.
BUILD   = .

OBJECTS = act_comm.o act_enter.o act_info.o act_move.o act_obj.o act_wiz.o \
          ban.o comm.o const.o db.o db2.o effects.o fight.o flags.o \
          handler.o healer.o interp.o note.o lookup.o magic.o magic2.o \
          music.o password.o recycle.o save.o scan.o skills.o special.o \
          tables.o update.o

O_FILES = $(addprefix $(BUILD)/,$(OBJECTS))

COMPILE = $(CC) $(CPPFLAGS) $(GLIB_CFLAGS) $(CFLAGS)

all: $(BUILD)/rom compile_commands.json

$(BUILD)/rom: $(O_FILES)
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $(O_FILES) $(LDLIBS)

# -MMD records which headers each object uses, so header edits trigger rebuilds.
$(BUILD)/%.o: %.c Makefile | $(BUILD)
	$(COMPILE) -MMD -MP -c -o $@ $<

$(BUILD):
	mkdir -p $@

# Tells editors that use clangd how each file is compiled.
compile_commands.json: Makefile
	@{ sep='['; for f in $(OBJECTS:.o=.c); do \
	    printf '%s\n{"directory": "%s", "file": "%s", "command": "%s"}' \
	        "$$sep" '$(CURDIR)' "$$f" '$(COMPILE) -c '"$$f"; sep=','; \
	done; printf '\n]\n'; } > $@

# Run the integration tests in ../tests. To run some of them: make test T=pit
test: $(BUILD)/rom
	ROM_BIN=$(abspath $(BUILD)/rom) python3 ../tests/run.py $(T)

# The same tests, on a build that reports undefined behavior and memory errors.
SANITIZE = BUILD=sanitize-build \
           CFLAGS='-std=gnu23 -Wall -O1 -g -fno-omit-frame-pointer \
           -fsanitize=address,undefined'

sanitize:
	$(MAKE) test $(SANITIZE)

# Random play on the same build, for about a minute. To repeat: make stress SEED=5
stress:
	$(MAKE) sanitize-build/rom $(SANITIZE)
	ROM_BIN=$(abspath sanitize-build/rom) python3 ../tests/stress.py $(SEED)

# A build that is easy to step through, because the compiler changes nothing.
debug:
	$(MAKE) debug-build/rom BUILD=debug-build CFLAGS='-std=gnu23 -Wall -O0 -g3'

GDB = gdb -q -iex 'set debuginfod enabled off' -x rom.gdb

# Debug the server. Type 'run' to start it, and 'help rom' for more commands.
gdb: debug
	$(GDB) debug-build/rom

# Look at the last crash of a server that was started with area/startup.
core:
	@core=$$(ls -t ../area/core* 2>/dev/null | head -n 1); \
	if [ -z "$$core" ]; then \
	    echo "No core dump in area/. If your system collects them, try: coredumpctl gdb"; \
	    exit 1; \
	fi; \
	$(GDB) -ex backtrace rom "$$core"

clean:
	rm -f rom $(OBJECTS) $(OBJECTS:.o=.d)
	rm -rf sanitize-build debug-build

.PHONY: all test sanitize stress debug gdb core clean

-include $(O_FILES:.o=.d)
