"""Starting, stopping and restarting through area/startup."""

import os
import signal
import subprocess

from harness import TIMEOUT, GameTest, wait_until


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
