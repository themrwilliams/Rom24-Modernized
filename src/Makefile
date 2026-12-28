# ROM 2.4 - builds on 64-bit Linux with GNU make and GCC.

CC      = gcc
CFLAGS  = -std=gnu17 -Wall -O -g
LDLIBS  = -lcrypt

O_FILES = act_comm.o act_enter.o act_info.o act_move.o act_obj.o act_wiz.o \
          alias.o ban.o comm.o const.o db.o db2.o effects.o fight.o flags.o \
          handler.o healer.o interp.o note.o lookup.o magic.o magic2.o \
          music.o recycle.o save.o scan.o skills.o special.o tables.o \
          update.o

rom: $(O_FILES)
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $(O_FILES) $(LDLIBS)

# -MMD records which headers each object uses, so header edits trigger rebuilds.
%.o: %.c Makefile
	$(CC) $(CPPFLAGS) $(CFLAGS) -MMD -MP -c -o $@ $<

clean:
	rm -f rom $(O_FILES) $(O_FILES:.o=.d)

.PHONY: clean

-include $(O_FILES:.o=.d)
