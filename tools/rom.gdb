# Loaded by 'make gdb' and 'make core'. Run gdb from the top of the repository.
# 'help rom' lists the commands defined here.

# The server expects to run in area/. 'run 4000' uses another port.
set cwd area
set args 9000

# The game ignores this signal: it only means that a player has disconnected.
handle SIGPIPE nostop noprint pass

set print pretty on
set pagination off
set history save off
set debuginfod enabled off

define rom
  help rom
end
document rom
Commands for looking at the game. They also work on a core dump.

  players       Everyone who is connected
  pchar CH      A short summary of a character, such as: pchar ch
  pobj OBJ      A short summary of an object, such as: pobj obj
  proom ROOM    A room with its people and objects, such as: proom ch->in_room
  break-bugs    Stop whenever the game logs a BUG

To see everything in a structure, use: print *ch
end

define players
  set $rom_d = descriptor_list
  while $rom_d
    printf "%3d  state %2d  %-15s  ", $rom_d->descriptor, $rom_d->connected, $rom_d->host
    if $rom_d->character
      if $rom_d->character->name
        printf "%s", $rom_d->character->name
      end
      if $rom_d->character->in_room
        printf " in %s [%d]", $rom_d->character->in_room->name, $rom_d->character->in_room->vnum
      end
    end
    printf "\n"
    set $rom_d = $rom_d->next
  end
end
document players
List everyone who is connected. State 0 means playing.
end

define pchar
  set $rom_c = (CHAR_DATA *) ($arg0)
  if !$rom_c
    printf "(none)\n"
  else
    if $rom_c->pIndexData
      printf "mob %d: %s\n", $rom_c->pIndexData->vnum, $rom_c->short_descr
    else
      printf "player: %s\n", $rom_c->name
    end
    printf "  level %d, position %d, hp %d/%d, mana %d/%d, move %d/%d\n", $rom_c->level, $rom_c->position, $rom_c->hit, $rom_c->max_hit, $rom_c->mana, $rom_c->max_mana, $rom_c->move, $rom_c->max_move
    if $rom_c->in_room
      printf "  in %s [%d]\n", $rom_c->in_room->name, $rom_c->in_room->vnum
    end
    if $rom_c->fighting
      printf "  fighting %s\n", $rom_c->fighting->name
    end
    set $rom_o = $rom_c->carrying
    while $rom_o
      printf "  has %s [%d], worn at %d\n", $rom_o->short_descr, $rom_o->pIndexData->vnum, $rom_o->wear_loc
      set $rom_o = $rom_o->next_content
    end
  end
end
document pchar
Summarize a character: pchar CH
end

define pobj
  set $rom_o = (OBJ_DATA *) ($arg0)
  if !$rom_o
    printf "(none)\n"
  else
    printf "object %d: %s\n", $rom_o->pIndexData->vnum, $rom_o->short_descr
    printf "  type %d, level %d, timer %d, values %d %d %d %d %d\n", $rom_o->item_type, $rom_o->level, $rom_o->timer, $rom_o->value[0], $rom_o->value[1], $rom_o->value[2], $rom_o->value[3], $rom_o->value[4]
    if $rom_o->carried_by
      printf "  carried by %s\n", $rom_o->carried_by->name
    end
    if $rom_o->in_obj
      printf "  inside %s\n", $rom_o->in_obj->short_descr
    end
    if $rom_o->in_room
      printf "  in %s [%d]\n", $rom_o->in_room->name, $rom_o->in_room->vnum
    end
  end
end
document pobj
Summarize an object: pobj OBJ
end

define proom
  set $rom_r = (ROOM_INDEX_DATA *) ($arg0)
  if !$rom_r
    printf "(none)\n"
  else
    printf "room %d: %s\n", $rom_r->vnum, $rom_r->name
    set $rom_c = $rom_r->people
    while $rom_c
      printf "  person: %s\n", $rom_c->name
      set $rom_c = $rom_c->next_in_room
    end
    set $rom_o = $rom_r->contents
    while $rom_o
      printf "  object: %s [%d]\n", $rom_o->short_descr, $rom_o->pIndexData->vnum
      set $rom_o = $rom_o->next_content
    end
  end
end
document proom
Show a room, its people and its objects: proom ROOM
end

define break-bugs
  break bug if descriptor_list != 0
  break bug_string if descriptor_list != 0
end
document break-bugs
Stop whenever the game logs a BUG while someone is connected. Use 'up' to see
what caused it. The complaints about the stock areas at startup are skipped.
end
