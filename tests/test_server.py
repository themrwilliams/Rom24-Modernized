"""Starting, stopping and restarting through area/startup."""

import os
import re
import signal
import subprocess

from harness import TIMEOUT, Client, GameTest, wait_until


class BanTest(GameTest):
    def check_ban(self, site, banned):
        boss = self.server.login("Boss", level=60)
        self.assertIn("127.0.0.1", boss.run("sockets"))
        boss.run(f"ban {site} all")
        client = Client(self.server.port, "visitor")
        self.server.clients.append(client)
        client.expect("site has been banned" if banned else "By what name")

    def test_exact_address(self):
        self.check_ban("127.0.0.1", True)

    def test_range(self):
        self.check_ban("127.0.*", True)

    def test_part_of_an_address(self):
        self.check_ban("*.0.0.*", True)

    def test_ban_again_replaces_the_ban(self):
        boss = self.server.login("Boss", level=60)
        boss.run("ban 10.0.0.1 all", "ban 10.0.0.2 all", "ban 10.0.0.3 all",
                 "ban 10.0.0.2 newbies", "ban 10.0.0.3 permit")
        self.assertEqual(
            re.findall(r"(10\.0\.0\.\d) +\d+ +(\w+)", boss.run("ban")),
            [("10.0.0.3", "permit"), ("10.0.0.2", "newbies"),
             ("10.0.0.1", "all")])

    def test_similar_address_is_not_banned(self):
        self.check_ban("127.0.0.10", False)


class StartupTest(GameTest):
    startup = True

    def test_restarts_after_a_crash(self):
        first = self.server.rom_pid()
        os.kill(first, signal.SIGKILL)
        self.server.wait_ready(boots=2)
        self.assertNotIn(self.server.rom_pid(), (None, first))
        self.server.login("Tester", level=1)

    def test_reboot_restarts_and_saves(self):
        client = self.server.login("Tester", level=60)
        self.server.player_path("Tester").unlink()
        client.send_line("reboot")
        client.expect_closed()
        self.server.wait_ready(boots=2)
        self.server.login("Tester")


class ShutdownTest(GameTest):
    startup = True
    may_exit = True

    def test_shutdown_ends_startup(self):
        client = self.server.login("Tester", level=60)
        client.send_line("shutdown")
        client.expect_closed()
        self.assertEqual(self.server.process.wait(TIMEOUT), 0)
        self.assertFalse((self.server.root / "area/shutdown.txt").exists())

    def test_old_core_dumps_are_removed(self):
        area = self.server.root / "area"
        for age in range(1, 6):
            path = area / f"core.{age}"
            path.write_text("")
            os.utime(path, (1_000_000 - age, 1_000_000 - age))
        # Not a signal that dumps core, so that the result is the same anywhere.
        os.kill(self.server.rom_pid(), signal.SIGKILL)
        self.server.wait_ready(boots=2)
        self.assertEqual(sorted(path.name for path in area.glob("core*")),
                         ["core.1", "core.2", "core.3"])

    def test_shutdown_by_an_invisible_immortal(self):
        client = self.server.login("Tester", level=60)
        client.run("invis")
        client.send_line("shutdown")
        client.expect_closed()
        self.assertEqual(self.server.process.wait(TIMEOUT), 0)

    def test_stopping_startup_stops_the_server(self):
        pid = self.server.rom_pid()
        self.server.process.terminate()
        self.assertEqual(self.server.process.wait(TIMEOUT), 143)
        wait_until(lambda: not os.path.exists(f"/proc/{pid}"), "rom to stop")

    def test_bad_ports_are_rejected(self):
        for port in ("80", "abc", "99999"):
            with self.subTest(port=port):
                result = subprocess.run(
                    [self.server.root / "area/startup", port],
                    capture_output=True, text=True, timeout=TIMEOUT)
                self.assertEqual(result.returncode, 1)
                self.assertIn("port must be", result.stderr)
