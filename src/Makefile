# ROM 2.4 - builds on 64-bit Linux with GNU make and GCC.

CC      = gcc
# _FORTIFY_SOURCE stops the server if a C string function would overflow an array.
CFLAGS  = -std=gnu23 -Wall -O -g -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3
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

clean:
	rm -f rom $(OBJECTS) $(OBJECTS:.o=.d)
	rm -rf sanitize-build

.PHONY: all test sanitize stress clean

-include $(O_FILES:.o=.d)
