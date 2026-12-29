#!/usr/bin/env python3
"""Play random games as fast as possible, looking for crashes and memory errors.

Usage: stress.py [seed ...]     Default: random seeds, one for each session.

Each session is a server with four mortals, an immortal and a new player who
between them use every command and spell in the source, and every mob, object
and room in the stock areas. A seed chooses the commands, but the server has
its own randomness and timing, so repeating a seed only makes a problem likely
to return.

STRESS_SECONDS is how long to play (default 50), and STRESS_JOBS how many
sessions to run at once.
"""

import os
import random
import re
import select
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("TEST_PULSE_MS", "2")

from harness import PASSWORD, PET, ROM_BIN, ROOT, TIMEOUT, GameError, Server

SECONDS = float(os.environ.get("STRESS_SECONDS", 50))
MAX_LOG = 200_000_000           # stop if the server floods its log

HARMLESS_BUGS = (
    "Fix_exits",                        # mismatched exits in the stock areas
    "Reset_area: 'E' or 'G': null mob",   # Moria: a map for a mob not reset
)

HEROES = ["Heroa", "Herob", "Heroc", "Herod"]
BOSS = "Boss"
NEWBIE = "Newbie"

# These can end the session or lock everyone out, so are only used as below.
RESTRICTED = {
    "advance", "allow", "ban", "delete", "deny", "disconnect", "freeze", "log",
    "newlock", "password", "permban", "quit", "reboot", "shutdown", "trust",
    "wizlock"}

KEYWORDS = (
    "self rex kitten monster beast guard cityguard fido hassan janitor wizard "
    "baker corpse sword bag pit potion scroll wand staff key portal fountain "
    "bread all all.sword 2.guard heroa herob heroc herod boss newbie "
    "north south east west up down 0 1 5 -1 100 99999 gold silver on off").split()
TEXTS = ["hello there", "%s%n%d", "{r$n $N $p $t", "a~b", "x" * 230, "'", ""]


def source(name):
    return (ROOT / "src" / name).read_text("latin-1")


def read_commands():
    """Return the names of mortal and immortal commands."""
    table = re.search(r"cmd_table\s*\[\]\s*=(.*?)\n};", source("interp.c"), re.S)
    entries = re.findall(
        r'^\s*{\s*"([^"]+)",\s*do_\w+,\s*POS_\w+,\s*(\w+)', table[1], re.M)
    mortal = [name for name, level in entries if level.isdigit()]
    immortal = [name for name, level in entries if not level.isdigit()]
    return mortal, immortal


def read_skills():
    """Return the names of spells and of other skills."""
    table = re.search(r"skill_table\s*\[MAX_SKILL\]\s*=(.*?)\n};",
                      source("tables.c"), re.S)
    entries = re.findall(
        r'"([^"]+)",\s*{[^}]*},\s*{[^}]*},\s*(\w+),', table[1])
    spells = [name for name, function in entries if function != "spell_null"]
    return spells, [name for name, function in entries
                    if function == "spell_null" and name != "reserved"]


def read_areas():
    """Return the vnums of mobs, objects, rooms, shopkeepers and shop rooms."""
    found = {"MOBILES": [], "OBJECTS": [], "ROOMS": []}
    keepers, places = set(), {}
    for path in sorted((ROOT / "data/area").glob("*.are")):
        text = path.read_text("latin-1")
        for section, vnums in found.items():
            body = re.search(rf"^#{section}\n(.*?)^#0\s*$", text, re.S | re.M)
            if body:
                vnums += re.findall(r"^#(\d+)\s*$", body[1], re.M)
        shops = re.search(r"^#SHOPS\n(.*?)^0\s*$", text, re.S | re.M)
        if shops:
            keepers.update(re.findall(r"^\s*(\d+)\s", shops[1], re.M))
        places.update(re.findall(r"^M\s+\d+\s+(\d+)\s+-?\d+\s+(\d+)", text, re.M))
    return (*found.values(), sorted(keepers),
            sorted({places[mob] for mob in keepers if mob in places}))


MORTAL, IMMORTAL = read_commands()
SPELLS, SKILLS = read_skills()
MOBS, OBJECTS, ROOMS, KEEPERS, SHOPS = read_areas()


# Charmed, so that it obeys orders.
CHARMED_PET = PET.replace("Act ", "AfBy S\nAct ", 1)


class Deck:
    """Deals items in random order, using all of them before repeating."""

    def __init__(self, rng, items):
        self.rng, self.items, self.left = rng, list(items), []

    def deal(self):
        if not self.left:
            self.left = self.items[:]
            self.rng.shuffle(self.left)
        return self.left.pop()


class Player:
    """Keeps one character logged in and sending commands."""

    def __init__(self, session, name):
        self.session, self.name = session, name
        self.client = None
        self.queue = []
        self.playing = False
        self.connect()

    def connect(self):
        session = self.session
        if self.client:
            self.client.close()
            session.server.clients.remove(self.client)
            self.client = None
        rng, path = session.rng, session.server.player_path(self.name)
        if self.name == NEWBIE:
            path.unlink(missing_ok=True)
        elif self.name == BOSS:
            session.server.add_player(BOSS, level=60, skills=SPELLS + SKILLS)
        elif not (self.playing and path.exists() and rng.random() < 0.5):
            # Otherwise carry on with what the server saved.
            objects = "".join(f"#O\nVnum {session.objects.deal()}\nNest 0\nEnd\n\n"
                              for _ in range(6))
            session.server.add_player(
                self.name, level=rng.choice([5, 20, 45]), skills=SPELLS + SKILLS,
                pet=CHARMED_PET, objects=objects, extra=f"Cla  {rng.randrange(4)}\n")
        self.queue = []
        self.playing = False
        self.heard = False
        self.started = self.sent = time.monotonic()
        try:
            self.client = session.server.connect(self.name)
        except (GameError, OSError):
            return                          # try again on the next turn
        self.send(self.name)

    def send(self, line):
        self.sent = time.monotonic()
        self.heard = False
        self.client.send_line(line)

    def receive(self):
        """Take any output, and note signs of trouble."""
        client = self.client
        client._receive(time.monotonic())
        if client._unread:
            self.heard = True
            self.tail = client._unread[-400:]
            self.session.count(client._unread)
            client._unread = ""
        if len(client.transcript) > 50_000:
            client.transcript = client.transcript[-5000:]

    def answer(self):
        """Return the reply to a login or character creation question."""
        rng = self.session.rng
        for pattern, reply in (
                (r"Did I get that right.*\? $", lambda: "y"),
                (r"(what IS it, then\?|Name:|be known\?) $", lambda: self.name),
                (r"[Pp]assword.*: $", lambda: PASSWORD),
                (r"Hit Return", lambda: ""),
                (r"alignment \(G/N/E\)\? $", lambda: rng.choice("gne")),
                (r"ethos \(L/N/C\)\? $", lambda: rng.choice("lnc")),
                (r"sex.*\? $", lambda: rng.choice("mf")),
                (r"race.*\? $",
                 lambda: rng.choice(["human", "elf", "dwarf", "giant"])),
                (r"Select a class.*: $",
                 lambda: rng.choice(["mage", "cleric", "thief", "warrior"])),
                (r"(Choice.*\?|points of skills and groups|didn't pick anything\.)\s*$",
                 lambda: rng.choice(
                    ["list", "learned", "info", "done", "help",
                     f"add {rng.choice(SKILLS)}", f"drop {rng.choice(SKILLS)}",
                     "add creation", "premise"])),
                (r"[Yy](es)?(/| or )[Nn]o?.*\? $", lambda: rng.choice("yyn")),
                (r"Your choice\? $",
                 lambda: rng.choice(["dagger", "sword", "mace"]))):
            if re.search(pattern, self.tail):
                if pattern == "Hit Return":
                    self.playing = True
                return reply()
        return None

    def act(self):
        """Send the next line, if the last one has been dealt with."""
        now = time.monotonic()
        if self.client is None or self.client.closed:
            self.connect()
            return
        if not self.playing:
            if now - self.started > 5:
                self.connect()              # stuck, or never answered
            elif self.heard:
                reply = self.answer()
                if reply is not None:
                    self.send(reply)
                elif self.name != NEWBIE or "Welcome to ROM" in self.tail:
                    # Reconnected to a character who was still in the game.
                    self.playing = "Password" not in self.tail
            return
        # A command may have no output, or be delayed.
        if not self.heard and now - self.sent < 0.05:
            return
        if not self.queue:
            self.queue = self.session.choose(self.name)
        self.send(self.queue.pop(0))


class Session:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.used = Counter()
        self.seen = Counter()
        self.mortal = Deck(self.rng, [c for c in MORTAL if c not in RESTRICTED])
        self.immortal = Deck(self.rng,
                             [c for c in IMMORTAL if c not in RESTRICTED])
        self.spells = Deck(self.rng, SPELLS)
        self.mobs = Deck(self.rng, MOBS)
        self.objects = Deck(self.rng, OBJECTS)
        self.rooms = Deck(self.rng, ROOMS)
        self.server = Server()

    def count(self, output):
        self.seen["kills"] += output.count("is DEAD!!")
        self.seen["deaths"] += output.count("You have been KILLED!!")

    def words(self):
        """Return random arguments."""
        rng = self.rng
        if rng.random() < 0.15:
            return rng.choice(TEXTS)
        return " ".join(rng.choice(KEYWORDS) for _ in range(rng.choice([0, 1, 1, 2, 3])))

    def choose(self, name):
        """Return the next few lines for a player to send."""
        if name == NEWBIE and self.rng.random() < 0.02:
            return ["quit"]                 # to create another character
        lines = (self.immortal_lines() if name == BOSS
                 and self.rng.random() < 0.8 else self.mortal_lines())
        for line in lines:
            self.used[line.split(" ", 1)[0]] += 1
        return lines

    def mortal_lines(self):
        rng = self.rng
        target = rng.choice(KEYWORDS[:24] + KEYWORDS[-32:-25])
        kind = rng.random()
        if kind < 0.40:
            return [f"{self.mortal.deal()} {self.words()}".rstrip()]
        if kind < 0.60:
            return [f"cast '{self.spells.deal()}' {rng.choice([target, '', 'self'])}"]
        if kind < 0.75:
            return [f"{rng.choice(['kill', 'murder', 'backstab', 'bash'])} {target}"]
        return list(rng.choice([
            ["stand", "wake"],
            ["get all", "wear all"],
            ["get all corpse", "sacrifice corpse"],
            ["put all pit", "get sword pit"],
            ["remove all", "drop all"],
            ["get all", "quaff potion", "recite scroll " + target],
            ["hold staff", "brandish", "hold wand", "zap " + target],
            ["get all", "eat bread", "drink fountain", "fill bag"],
            ["list", "buy 1", "buy 2*1", "value sword"]
            + [f"sell {item}" for item in ("sword", "wand", "potion", "scroll", "bag")],
            ["list", "buy kitten rex", "buy 3"],
            ["heal", "heal " + rng.choice(["light", "refresh", "mana", "curse"])],
            ["train", "train str", "train hp", "practice", "practice bash"],
            ["gain list", "gain convert", "gain points", "gain healing"],
            ["note to all", "note subject " + self.words(), "note + " + self.words(),
             "note + more", "note -", "note show",
             rng.choice(["note send", "note post", "note clear"])],
            [rng.choice(["note", "idea", "news", "changes"]) + " " + verb
             for verb in ("list", "read", "read 1", "remove 0", "delete 0", "catchup")],
            ["news to all", "news subject x", "news + y", "news post"],
            ["changes to all", "changes subject x", "changes + y", "changes post"],
            ["follow heroa", "group herob", "group rex", "order all kill " + target],
            ["enter portal", "recall"],
            [f"{verb} {direction}" for direction in [rng.choice(
                ["north", "south", "east", "west", "up", "down"])]
             for verb in ("unlock", "pick", "open", "close", "lock", "open")]
            + ["north", "south", "east", "west", "up", "down"],
            [f"cast '{spell}' {rng.choice(['sword', 'wand', 'staff', 'bag', 'potion'])}"
             for spell in ("identify", "enchant weapon", "enchant armor", "recharge",
                           "fireproof", "bless", "curse", "create water", "poison",
                           "detect poison", "invisibility", "remove curse")],
            [f"password {PASSWORD} secret2", f"password secret2 {PASSWORD}"],
            ["title " + self.words(), "description + " + self.words(),
             "description -", "prompt %h %m %v %x %g %a %r %e %c %z %%"],
            ["gtell " + self.words(), "tell herob hi", "reply " + self.words()],
            ["autosac", "autoloot", "autogold", "autosplit", "autoassist"],
            ["sleep", "wake", "rest bed", "sit bench", "stand"],
            ["sneak", "hide", "steal " + rng.choice(["sword ", "coins "]) + target],
            ["save"], ["quit"], ["save"], ["save"], ["save"],
            ["delete", "delete"] if rng.random() < 0.2 else ["score"],
        ]))

    def immortal_lines(self):
        rng = self.rng
        hero = rng.choice(HEROES).lower()
        target = rng.choice([hero, hero, "rex", "guard", "monster", "newbie"])
        number = rng.choice(["0", "1", "15", "-1", "100", "99999"])
        kind = rng.random()
        if kind < 0.25:
            return [f"{self.immortal.deal()} {self.words()}".rstrip()]
        if kind < 0.45:
            return [f"goto {self.rooms.deal()}", "transfer all"]
        if kind < 0.65:
            return [f"load obj {self.objects.deal()}" for _ in range(3)] + [
                rng.choice(["drop all", "wear all", "give sword " + hero, "purge"])]
        if kind < 0.80:
            return [f"load mob {rng.choice([self.mobs.deal(), rng.choice(KEEPERS)])}",
                    rng.choice(["purge", "restore all", "score"])]
        return list(rng.choice([
            [f"goto {rng.choice(SHOPS)}", "transfer all"],
            ["restore all", "peace"],
            ["purge", f"purge {target}"],
            [f"slay {target}"],
            [f"at {target} {rng.choice(['purge', 'look', 'slay ' + target])}"],
            [f"force {target} {rng.choice(MORTAL)} {self.words()}"],
            ["force all " + rng.choice(["stand", "save", "quit", "recall", "get all"])],
            ["force gods look", "force players look"],
            [f"disconnect {hero}"],
            [f"snoop {hero}", "snoop self"],
            [f"switch {rng.choice(['rex', 'guard'])}", "look", "return"],
            [f"advance {hero} {rng.randint(1, 51)}"],
            [f"trust {hero} {rng.randint(0, 51)}"],
            [f"freeze {hero}", f"freeze {hero}"],
            [f"deny {hero}"],
            ["wizlock", "wizlock"], ["newlock", "newlock"],
            ["ban *example.com all", "ban", "allow example.com"],
            ["permban test.example newbies", "allow test.example"],
            [f"set char {target} " + rng.choice(
                ["str", "sex", "class", "level", "gold", "hp", "mana", "practice",
                 "align", "ethos", "dammod", "expmod", "thirst", "hunger", "race", "group"]) + " "
             + rng.choice([number, "elf", "mage", "lawful"])],
            [f"set skill {target} {rng.choice(SKILLS + ['all'])} {number}"],
            [f"set obj {rng.choice(['sword', 'potion', 'bag'])} " + rng.choice(
                ["v0", "v1", "v2", "v3", "v4", "extra", "wear", "level", "weight",
                 "cost", "timer"]) + f" {number}"],
            [f"set room {rng.choice(ROOMS)} {rng.choice(['flags', 'sector'])} {number}"],
            [f"string char {target} " + rng.choice(
                ["name", "short", "long", "title", "spec", "description"])
             + " " + self.words()],
            ["string obj sword " + rng.choice(["name", "short", "long", "ed blade"])
             + " " + self.words()],
            [f"flag {rng.choice(['char', 'mob'])} {target} " + rng.choice(
                ["act", "aff", "imm", "res", "vuln", "off", "form", "parts", "comm",
                 "plr"]) + rng.choice([" + ", " - ", " "])
             + rng.choice(["detect_magic", "sneak", "fire", "autoloot", "aggressive"])],
            [f"stat {rng.choice(['mob ' + target, 'obj sword', 'room', target])}"],
            [f"clone {rng.choice(['mob rex', 'obj sword', 'guard', 'bag'])}"],
            [f"vnum {rng.choice(['mob guard', 'obj sword', 'skill all'])}"],
            [f"pardon {hero} killer", f"protect {hero}", f"penalty {hero}"],
        ]))

    def play(self):
        """Play until time runs out. Raise GameError if the server fails."""
        server = self.server
        server.start()
        players = [Player(self, name) for name in [BOSS, NEWBIE, *HEROES]]
        players[0].queue = ["log all", "holylight", "wiznet on"]
        end = time.monotonic() + SECONDS
        last_output = time.monotonic()
        while time.monotonic() < end:
            if server.process.poll() is not None:
                raise GameError("the server stopped")
            by_socket = {p.client.sock: p for p in players
                         if p.client and not p.client.closed}
            ready = select.select(list(by_socket), [], [], 0.01)[0]
            for sock in ready:
                by_socket[sock].receive()
                last_output = time.monotonic()
            if time.monotonic() - last_output > TIMEOUT:
                raise GameError("the server stopped responding")
            if (server.var / "log/1000.log").stat().st_size > MAX_LOG:
                raise GameError("the server flooded its log")
            for player in players:
                try:
                    player.act()
                except (GameError, OSError):
                    # Often just a hang-up; the checks above catch the rest.
                    if player.client:
                        player.client.closed = True
        self.shut_down(players)

    def shut_down(self, players):
        """Stop the server normally, so that it checks for leaks."""
        for player in players:
            if player.client:
                player.client.close()
        self.server.add_player("Closer", level=60)
        try:
            closer = self.server.connect("Closer")
            for line in ("Closer", PASSWORD, "", ""):
                closer.send_line(line)
                time.sleep(0.2)
            closer.send_line("shutdown")
        except (GameError, OSError):
            pass
        code = self.server.process.wait(TIMEOUT)
        if code != 0:
            raise GameError(f"the server exited with status {code}")


def frames(report):
    """Return the innermost few places in our source from a stack trace."""
    places = re.findall(r"^\s+#\d+ \S+ in (\w+) \S*/src/(\w+\.c:\d+)", report, re.M)
    return " < ".join(f"{function} ({place})" for function, place in places[:4])


def find_problems(log):
    """Return a Counter of the distinct problems in a server log."""
    problems = Counter()
    for line in re.findall(r"^(?:\S*/)?(\w+\.c:\d+:\d+: runtime error: .*)", log, re.M):
        problems[re.sub(r"0x\w+", "ADDRESS", line)] += 1
    for start in re.finditer(r"ERROR: AddressSanitizer: ([\w-]+)", log):
        report = log[start.start():start.start() + 20_000]
        text = f"{start[1]}: {frames(report.split(chr(10) * 2)[0])}"
        for word in ("freed by", "allocated by"):
            if word in report:
                text += f"\n      {word} {frames(report.split(word, 1)[1].split(chr(10) * 2)[0])}"
        problems[text] += 1
    for size, report in re.findall(
            r"^(Direct leak of \d+ byte).*?\n(.*?)\n\n", log + "\n\n", re.S | re.M):
        problems[re.sub(r" of \d+ byte", "", size) + ": " + frames(report)] += 1
    for bug in re.findall(r"BUG: (.*)", log):
        if not bug.startswith(HARMLESS_BUGS):
            problems["BUG: " + re.sub(r"\d+", "N", bug)] += 1
    return problems


def run_session(seed):
    session = Session(seed)
    failure = None
    try:
        session.play()
    except Exception as error:              # report it with the server's log
        failure = f"{type(error).__name__}: {error}"
    finally:
        session.server.stop()
        log = session.server.log()
        session.server.remove()
    problems = find_problems(log)
    if failure or problems:
        path = ROM_BIN.parent / f"stress-{seed}.log"
        path.write_text(log, "latin-1")
    return seed, failure, problems, session.used, session.seen


def main():
    jobs = int(os.environ.get("STRESS_JOBS", max(1, (os.cpu_count() or 2) // 2)))
    seeds = [int(seed) for seed in sys.argv[1:]] or [
        random.randrange(1_000_000) for _ in range(jobs)]
    print(f"Playing {len(seeds)} sessions of {SECONDS:.0f} seconds...", flush=True)
    for old in ROM_BIN.parent.glob("stress-*.log"):
        old.unlink()
    failed, problems, used = False, Counter(), Counter()
    with ProcessPoolExecutor(jobs) as pool:
        for seed, failure, found, commands, seen in pool.map(run_session, seeds):
            print(f"seed {seed}: {commands.total()} commands, {seen['kills']} kills, "
                  f"{seen['deaths']} player deaths: {failure or 'finished'}")
            if failure or found:
                print(f"    log: {ROM_BIN.parent / f'stress-{seed}.log'}")
            failed = failed or bool(failure)
            problems += found
            used += commands
    unused = {*MORTAL, *IMMORTAL} - {*used} - {"shutdown", "reboot", "log"}
    if unused:
        print("Commands not used:", *sorted(unused))
    for problem, count in problems.most_common():
        print(f"  {count} x {problem}")
    print("FAILED" if failed or problems else "No problems found.")
    sys.exit(1 if failed or problems else 0)


if __name__ == "__main__":
    main()
