"""Creating, saving and loading characters."""

import gzip
import re
import time

from harness import PASSWORD, GameTest, player_file

BAG = "#O\nVnum 3010\nNest 0\nWt   7\nEnd\n\n"
SWORD_IN_BAG = (
    "#O\nVnum 3022\nEnchanted\nNest 1\nName odd sword~\nShD  an odd sword~\n"
    "ExtF 64\nVal  1 3 7 3 0\nCost 99\nLev  20\nTime 33\n"
    "Affc 'reserved' 1 20 -1 2 18 0\nExDe odd~ Very\nodd.\n~\nEnd\n\n")
PET = (
    "#PET\nVnum 3090\nName kitten rex~\nLogO 1\nSex  1\n"
    "HMV  20 20 100 100 100 100\nAct  AISa\nPos  8\nACs  90 90 90 90\n"
    "Attr 11 11 11 11 11\nAMod 0 0 0 0 0\nEnd\n")


class CharacterTest(GameTest):

    def test_create_and_log_back_in(self):
        client = self.server.connect("Newbie")
        for prompt, answer in (
                (None, "Newbie"),
                (r"\(Y/N\)\? ", "y"),
                (r"password for Newbie: ", PASSWORD),
                (r"retype password: ", PASSWORD),
                (r"What is your race .*\? ", "human"),
                (r"your sex \(M/F\)\? ", "male"),
                (r"Select a class .*: ", "warrior"),
                (r"alignment \(G/N/E\)\? ", "neutral"),
                (r"Customize \(Y/N\)\? ", "n"),
                (r"Your choice\? ", "sword")):
            if prompt:
                client.expect(prompt)
            client.send_line(answer)
        client.enter_game()
        self.assertIn("Mud School", client.run("look"))
        self.assertIn("sword", client.run("equipment"))
        client.quit()

        client = self.server.login("Newbie")
        self.assertIn("Mud School", client.run("look"))

    def test_wrong_password_is_rejected(self):
        self.server.add_player("Tester")
        client = self.server.connect("Tester")
        client.send_line("Tester")
        client.expect("Password: ")
        client.send_line("guess")
        self.assertIn("Wrong password", client.expect_closed())

    def test_save_is_immediate(self):
        client = self.server.login("Tester", level=5)
        path = self.server.player_path("Tester")
        path.unlink()
        started = time.monotonic()
        output = client.run("save", "save", "save")
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(output.count("Saving."), 3)
        self.assertIn("Name Tester~", path.read_text("latin-1"))

    def test_everything_survives_save_and_load(self):
        self.server.login(
            "Tester", level=20, objects=BAG + SWORD_IN_BAG, pet=PET,
            extra="Affc 'bless'   0  30  50   2  18          0\n").quit()
        path = self.server.player_path("Tester")
        first = path.read_text("latin-1")
        for text in ("Affc 'bless'", "Vnum 3010",
                     "ShD  an odd sword~", "Enchanted", "Time 33",
                     "Affc 'reserved'", "ExDe odd~ Very", "Name kitten rex~"):
            self.assertIn(text, first)

        client = self.server.login("Tester")
        self.assertIn("an odd sword", client.run("look in 1.pit"))
        client.quit()
        # Only the clock may differ after another round trip.
        clock = re.compile(r"(?m)^(LogO|Plyd) .*\n")
        self.assertEqual(clock.sub("", path.read_text("latin-1")),
                         clock.sub("", first))

    def test_sleeping_pet_stays_asleep_when_saved(self):
        client = self.server.login("Tester", level=60, pet=PET)
        client.run("force rex sleep", "save")
        self.assertIn("Position: sleeping", client.run("stat mob rex"))
        client.quit()
        client = self.server.login("Tester")
        self.assertIn("Position: sleeping", client.run("stat mob rex"))

    def test_compressed_player_file(self):
        path = self.server.root / "player" / "Tester.gz"
        path.write_bytes(gzip.compress(player_file("Tester", level=7).encode()))
        client = self.server.login("Tester")
        self.assertRegex(client.run("score"), r"level 7\b")
        self.assertFalse(path.exists())

    def test_old_player_file_is_refused_and_untouched(self):
        self.server.add_player("Tester", version=4)
        path = self.server.player_path("Tester")
        before = path.read_bytes()
        client = self.server.connect("Tester")
        client.send_line("Tester")
        self.assertIn("denied access", client.expect_closed())
        self.assertEqual(path.read_bytes(), before)
        self.assertIn("unsupported player file (version 4", self.server.log())


class RemovedFieldTest(GameTest):
    allowed_bugs = ("Fread_char: no match",)

    def test_saved_aliases_are_dropped(self):
        """Older player files can contain aliases, which no longer exist."""
        client = self.server.login("Tester", level=7,
                                   extra="Alias gg get all corpse~\n")
        self.assertIn("Huh?", client.run("gg"))
        self.assertIn("level 7,", client.run("score"))
        client.quit()
        saved = self.server.player_path("Tester").read_text("latin-1")
        self.assertNotIn("Alias", saved)
