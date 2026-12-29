"""Runs a real ROM server in a temporary directory and plays it over a socket."""

import itertools
import os
import re
import resource
import shutil
import signal
import socket
import subprocess
import tempfile
import time
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM_BIN = Path(os.environ.get("ROM_BIN", ROOT / "build/normal/rom")).resolve()
TIMEOUT = 20            # seconds to wait for anything before failing
NORMAL_PULSE_MS = 250   # the length of a game pulse in normal play
PULSE_MS = int(os.environ.get("TEST_PULSE_MS", 10))     # and in tests
PASSWORD = "secret"
PASSWORD_HASH = (
    "$y$j9T$yBAI3kYgQW1yQHyyTT7Aw."
    "$phi8oM/tbR7vCDJJZxi7.ApNjBNyLpw9tjGn9QbzSV2")

# A kitten, for the pet field of a player file.
PET = (
    "#PET\nVnum 3090\nName kitten rex~\nLogO 1\nSex  1\n"
    "HMV  20 20 100 100 100 100\nAct  AISa\nAfBy S\nPos  8\nACs  90 90 90 90\n"
    "Attr 11 11 11 11 11\nAMod 0 0 0 0 0\nEnd\n")


class GameError(AssertionError):
    """The server or a session did not behave as a test needed it to."""


def wait_until(condition, what, timeout=TIMEOUT):
    """Poll until condition() is truthy, and return its value."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = condition()
        if value:
            return value
        time.sleep(0.05)
    raise GameError(f"timed out waiting for {what}")


def player_file(name, level=1, room=3001, version=5, skills=(), objects="",
                pet="", extra=""):
    """Return the text of a player file. The password is PASSWORD."""
    skill_lines = "".join(f"Sk 100 '{skill}'\n" for skill in skills)
    trust = f"Tru  {level}\n" if level > 51 else ""
    # Quitting also disconnects every character with the same id.
    player_id = zlib.crc32(name.encode()) >> 1
    return (
        f"#PLAYER\nName {name}~\nId   {player_id}\nLogO {int(time.time())}\n"
        f"Vers {version}\nProm <%hhp %mm %vmv> ~\nRace human~\nSex  1\nCla  0\n"
        f"Levl {level}\n{trust}Plyd 0\nNot  0 0 0 0 0\nScro 0\nRoom {room}\n"
        "HMV  1000 1000 1000 1000 1000 1000\nGold 1000\nSilv 1000\n"
        f"Exp  {level * 1000}\nAct  Q\nComm NO\nPos  8\nAlig  0\n"
        "Attr 18 18 18 18 18\nAMod 0 0 0 0 0\n"
        f"Pass {PASSWORD_HASH}~\nTitl  the Tester~\nPnts 40\nTSex 1\nLLev 0\n"
        "HMVP 1000 1000 1000\nCnd  0 48 48 48\n"
        f"{skill_lines}{extra}End\n\n{objects}{pet}#END\n")


class Client:
    """One telnet session."""

    _markers = itertools.count(1)

    def __init__(self, port, label):
        self.label = label
        self.transcript = ""
        self._unread = ""
        self._partial = b""
        self.prompts = 0        # telnet "go ahead" signals received
        self.closed = False
        self.sock = socket.create_connection(("127.0.0.1", port), TIMEOUT)

    def _receive(self, deadline):
        self.sock.settimeout(max(0.01, deadline - time.monotonic()))
        try:
            data = self.sock.recv(65536)
        except TimeoutError:
            return
        except ConnectionError:
            data = b""
        if not data:
            self.closed = True
            return
        # Drop telnet commands, which may be split between reads.
        data = self._partial + data
        self._partial = re.search(rb"(\xff[\xfb-\xfe]?)?\Z", data)[0]
        data = data[:len(data) - len(self._partial)]
        self.prompts += data.count(b"\xff\xf9")
        text = re.sub(rb"\xff[\xfb-\xfe].|\xff.", b"", data, flags=re.S)
        text = text.decode("latin-1").replace("\r", "")
        self.transcript += text
        self._unread += text

    def expect(self, pattern, timeout=TIMEOUT):
        """Wait for a regular expression; return the output up to its end."""
        deadline = time.monotonic() + timeout
        while True:
            match = re.search(pattern, self._unread)
            if match:
                output = self._unread[:match.end()]
                self._unread = self._unread[match.end():]
                return output
            if self.closed:
                raise GameError(f"{self.label}: closed waiting for {pattern!r}")
            if time.monotonic() >= deadline:
                raise GameError(f"{self.label}: timed out waiting for {pattern!r}")
            self._receive(deadline)

    def send_line(self, line=""):
        """Send a line without waiting for a reply."""
        self.transcript += f"[{line}]\n"
        try:
            self.sock.sendall(line.encode("latin-1") + b"\r\n")
        except ConnectionError as error:
            raise GameError(f"{self.label}: cannot send {line!r}: {error}")

    def run(self, *commands):
        """Run commands and return their output once all of them are done.

        The server handles commands in order, so a final command that echoes
        back a unique marker shows the ones before it have finished, including
        any delay they impose. 'put' into a container that does not exist does
        that with no side effects. The character must not be asleep.
        """
        for command in commands:
            self.send_line(command)
        marker = f"marker{next(self._markers)}"
        self.send_line(f"put x {marker}")
        output = self.expect(rf"I see no {marker} here\.")
        return output.rsplit("\n", 1)[0]

    def enter_game(self):
        """Page through the messages of the day until the first prompt.

        Each page must be answered as it appears: the server treats several
        blank lines sent together as one.
        """
        while "Hit Return" in self.expect(r"Hit Return to continue|\dmv> "):
            self.send_line()

    def expect_closed(self, timeout=TIMEOUT):
        """Wait for the server to hang up; return the remaining output."""
        deadline = time.monotonic() + timeout
        while not self.closed:
            if time.monotonic() >= deadline:
                raise GameError(f"{self.label}: server did not hang up")
            self._receive(deadline)
        output, self._unread = self._unread, ""
        return output

    def quit(self):
        """Leave the game, which also saves the character."""
        self.send_line("quit")
        output = self.expect_closed()
        self.close()
        return output

    def close(self):
        self.closed = True
        self.sock.close()


class Server:
    """A server in its own temporary directory, on its own port.

    With startup=True it is run by tools/startup, as in normal use.
    """

    def __init__(self, startup=False, pulse_ms=PULSE_MS):
        if not ROM_BIN.is_file():
            raise GameError(f"{ROM_BIN} not found; run 'make' first")
        self.root = Path(tempfile.mkdtemp(prefix="rom-test-"))
        self.var = self.root / "var"
        for name in ("player", "notes", "log"):
            (self.var / name).mkdir(parents=True)
        # Links, not copies: the server only reads data/, and running a file
        # just written by another thread can fail with "Text file busy".
        (self.root / "data").symlink_to(ROOT / "data")
        for name, target in (("build/normal/rom", ROM_BIN),
                             ("tools/startup", ROOT / "tools/startup")):
            (self.root / name).parent.mkdir(parents=True)
            (self.root / name).symlink_to(target)
        self.pick_port()
        self.startup = startup
        self.pulse_ms = pulse_ms
        self.process = None
        self.clients = []

    def pick_port(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]

    def start(self):
        for _ in range(5):
            try:
                return self._start()
            except GameError:
                # Something else may have taken the port since pick_port.
                log = self.var / "log/1000.log"
                if self.startup or not log.exists() or (
                        "bind: Address already in use" not in self.log()):
                    raise
                self.process.wait()
                log.unlink()
                self.pick_port()
        raise GameError("no free port")

    def _start(self):
        program = "../tools/startup" if self.startup else "../build/normal/rom"
        output = self.var / ("startup.out" if self.startup else "log/1000.log")
        with open(output, "ab") as stream:
            self.process = subprocess.Popen(
                [program, str(self.port)], cwd=self.var,
                stdin=subprocess.DEVNULL, stdout=stream, stderr=stream,
                env=dict(os.environ, ROM_RESTART_DELAY="0",
                         ROM_PULSE_MS=str(self.pulse_ms)),
                start_new_session=True,
                restore_signals=False)      # for limit_file_size
        self.wait_ready()

    def wait_ready(self, boots=1):
        """Wait until the server has finished booting for the nth time."""
        def ready():
            if self.log().count("ready to rock") >= boots:
                return True
            if self.process.poll() is not None:
                raise GameError("server exited while starting")
            return False
        wait_until(ready, "the server to boot")

    def log(self):
        return "".join(path.read_text("latin-1")
                       for path in sorted((self.var / "log").glob("*.log")))

    def rom_pid(self):
        """Return the pid of the rom process that tools/startup is running."""
        for stat in Path("/proc").glob("[0-9]*/stat"):
            try:
                pid, rest = stat.read_text().split(" (", 1)
            except (OSError, ValueError):
                continue
            name, fields = rest.rsplit(") ", 1)
            if name == "rom" and int(fields.split()[1]) == self.process.pid:
                return int(pid)
        return None

    def limit_file_size(self, size):
        """Make writes past this size fail, like on a full disk. None: any."""
        hard = resource.prlimit(self.process.pid, resource.RLIMIT_FSIZE)[1]
        resource.prlimit(self.process.pid, resource.RLIMIT_FSIZE,
                         (hard if size is None else size, hard))

    def player_path(self, name):
        return self.var / "player" / name

    def add_player(self, name, **fields):
        self.player_path(name).write_text(player_file(name, **fields), "latin-1")

    def connect(self, label="session"):
        client = Client(self.port, label)
        self.clients.append(client)
        client.expect(r"By what name do you wish to be known\? ")
        return client

    def login(self, name, password=PASSWORD, **fields):
        """Log in, first creating the player file if fields are given."""
        if fields:
            self.add_player(name, **fields)
        client = self.connect(name)
        client.send_line(name)
        client.expect("Password: ")
        client.send_line(password)
        client.enter_game()
        return client

    def stop(self):
        """Stop everything. Return an exit code if it had already exited."""
        for client in self.clients:
            client.close()
        if self.process is None:
            return None
        code = self.process.poll()
        if code is None:
            self.process.terminate()
            try:
                self.process.wait(TIMEOUT)
            except subprocess.TimeoutExpired:
                pass
        try:
            os.killpg(self.process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        self.process.wait()
        return code

    def remove(self):
        shutil.rmtree(self.root, ignore_errors=True)


class GameTest(unittest.TestCase):
    """Base class: gives each test a fresh server as self.server.

    After each test, fails if the server crashed, logged an unexpected BUG, or
    reported undefined behavior or a memory error (in a sanitizer build).
    """

    startup = False             # run the server through tools/startup
    pulse_ms = PULSE_MS         # game speed; 250 is normal play
    may_exit = False            # the test shuts the server down itself
    allowed_bugs = ()           # BUG messages the test causes on purpose

    def setUp(self):
        self.server = Server(startup=self.startup, pulse_ms=self.pulse_ms)
        self.addCleanup(self.server.remove)
        self.addCleanup(self._stop)
        self.server.start()

    def _stop(self):
        code = self.server.stop()
        log = self.server.log()
        self.diagnostics = self._diagnostics(log)
        if code is not None and not self.may_exit:
            self.fail(f"server exited during the test with status {code}")
        self.assertEqual(
            re.findall(r".*(?:runtime error|ERROR: \w+Sanitizer).*", log), [])
        # The stock areas contain some mismatched exits.
        allowed = ("Fix_exits", *self.allowed_bugs)
        bugs = [bug for bug in re.findall(r"BUG: (.*)", log)
                if not bug.startswith(allowed)]
        self.assertEqual(bugs, [], "unexpected BUG messages")

    def _diagnostics(self, log):
        parts = [f"--- {client.label} ---\n{client.transcript[-3000:]}"
                 for client in self.server.clients]
        lines = log.splitlines()
        # A sanitizer report ends with a long dump; its start is what matters.
        reports = [number for number, line in enumerate(lines)
                   if "ERROR: AddressSanitizer" in line]
        start = max(0, reports[0] - 10) if reports else max(0, len(lines) - 15)
        parts.append("--- server log ---\n" + "\n".join(lines[start:start + 60]))
        return "\n".join(parts)
