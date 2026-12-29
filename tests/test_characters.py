"""Creating, saving and loading characters."""

import re
import time

from harness import PASSWORD, PASSWORD_HASH, PET, NORMAL_PULSE_MS, GameTest

BAG = "#O\nVnum 3010\nNest 0\nWt   7\nEnd\n\n"
SWORD_IN_BAG = (
    "#O\nVnum 3022\nEnchanted\nNest 1\nName odd sword~\nShD  an odd sword~\n"
    "ExtF 64\nVal  1 3 7 3 0\nCost 99\nLev  20\nTime 33\n"
    "Affc 'reserved' 1 20 -1 2 18 0\nExDe odd~ Very\nodd.\n~\nEnd\n\n")


class CharacterTest(GameTest):

    def test_mob_names_are_refused(self):
        client = self.server.connect("Hassan")
        client.send_line("Hassan")
        client.expect("Illegal name, try another")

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
                (r"alignment \(G/N/E\)\? ", "good"),
                (r"ethos \(L/N/C\)\? ", "good"),
                (r"not a valid ethos\.\s+Which ethos \(L/N/C\)\? ", "lawful"),
                (r"Customize \(Y/N\)\? ", "n"),
                (r"Your choice\? ", "sword")):
            if prompt:
                client.expect(prompt)
            client.send_line(answer)
        client.enter_game()
        self.assertIn("Mud School", client.run("look"))
        self.assertIn("sword", client.run("equipment"))
        self.assertIn("Alignment: saintly  Ethos: lawful", client.run("score"))
        client.quit()
        self.assertIn("\nEtho lawful~\n",
                      self.server.player_path("Newbie").read_text("latin-1"))

        client = self.server.login("Newbie")
        self.assertIn("Mud School", client.run("look"))
        self.assertIn("Ethos: lawful", client.run("score"))

    def test_ethos_of_players_and_pets(self):
        """A file without an ethos means none."""
        client = self.server.login("Tester", level=60, pet=PET)
        self.assertIn("Alignment: neutral  Ethos: none", client.run("score"))
        self.assertRegex(client.run("stat mob rex"), r"Align: -?\d+  Ethos: none")

        client.run("set char tester ethos chaotic", "set char rex ethos law")
        self.assertIn("must be none, lawful, neutral, or chaotic",
                      client.run("set char rex ethos good"))
        client.quit()
        client = self.server.login("Tester")
        self.assertIn("Ethos: chaotic", client.run("stat mob tester"))
        self.assertIn("Ethos: lawful", client.run("stat mob rex"))

        client.run("set char rex ethos none")
        self.assertIn("Ethos: none", client.run("stat mob rex"))

    def test_wrong_password_is_rejected(self):
        self.server.add_player("Tester")
        client = self.server.connect("Tester")
        client.send_line("Tester")
        client.expect("Password: ")
        client.send_line("guess")
        self.assertIn("Wrong password", client.expect_closed())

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

    def test_old_player_file_is_refused_and_untouched(self):
        self.server.add_player("Tester", version=4)
        path = self.server.player_path("Tester")
        before = path.read_bytes()
        client = self.server.connect("Tester")
        client.send_line("Tester")
        self.assertIn("denied access", client.expect_closed())
        self.assertEqual(path.read_bytes(), before)
        self.assertIn("unsupported player file (version 4", self.server.log())


class NormalSpeedTest(GameTest):
    pulse_ms = NORMAL_PULSE_MS

    def test_save_is_immediate(self):
        client = self.server.login("Tester", level=5)
        path = self.server.player_path("Tester")
        path.unlink()
        started = time.monotonic()
        output = client.run("save", "save", "save")
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(output.count("Saving."), 3)
        self.assertIn("Name Tester~", path.read_text("latin-1"))


class FailedSaveTest(GameTest):
    """A full disk must not damage the files that are already there."""
    allowed_bugs = ("Save_char_obj: could not save",)

    def test_player_file(self):
        client = self.server.login("Tester", level=60)
        path = self.server.player_path("Tester")
        before = path.read_bytes()
        self.server.limit_file_size(100)
        self.assertIn("could not be saved", client.run("save"))
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(list(path.parent.iterdir()), [path])
        self.server.limit_file_size(None)
        self.assertIn("Saving.", client.run("save"))
        self.assertNotEqual(path.read_bytes(), before)

    def test_notes(self):
        client = self.server.login("Tester", level=60)
        path = self.server.var / "notes/notes.not"

        def post(subject):
            return client.run("note to all", f"note subject {subject}",
                              "note + " + "text " * 20, "note post")

        self.assertNotIn("could not be saved", post("first") + post("second"))
        before = path.read_bytes()
        self.assertEqual(before.count(b"Subject"), 2)
        self.server.limit_file_size(200)
        self.assertIn("could not be saved", post("third"))
        self.assertEqual(path.read_bytes(), before)
        self.assertIn("could not be saved", client.run("note remove 0"))
        self.assertEqual(path.read_bytes(), before)
        self.server.limit_file_size(None)
        self.assertNotIn("could not be saved", client.run("note remove 0"))
        self.assertEqual(re.findall(rb"Subject (.*)~", path.read_bytes()),
                         [b"third"])

    def test_bans(self):
        client = self.server.login("Tester", level=60)
        path = self.server.var / "ban.txt"
        client.run("permban 10.0.0.1", "permban 10.0.0.2")
        before = path.read_bytes()
        self.assertEqual(before.count(b"\n"), 2)
        self.server.limit_file_size(40)
        self.assertIn("could not be saved", client.run("permban 10.0.0.3"))
        self.assertEqual(path.read_bytes(), before)
        self.server.limit_file_size(None)
        client.run("allow 10.0.0.1", "allow 10.0.0.2")
        self.assertIn(b"10.0.0.3", path.read_bytes())
        client.run("allow 10.0.0.3")
        self.assertFalse(path.exists())


class QuitTest(GameTest):

    def test_quit_during_a_second_login(self):
        """Quitting drops another login that has not entered the game."""
        first = self.server.login("Tester", level=5, pet=PET)
        second = self.server.connect("Second")
        second.send_line("Tester")
        second.expect("Password: ")
        first.quit()
        second.expect_closed()
        self.server.login("Tester")


class PasswordTest(GameTest):

    def saved_hash(self, name):
        text = self.server.player_path(name).read_text("latin-1")
        return re.search(r"(?m)^Pass (.*)~$", text)[1]

    def assert_rejected(self, name, password):
        client = self.server.connect(name)
        client.send_line(name)
        client.expect("Password: ")
        client.send_line(password)
        self.assertIn("Wrong password", client.expect_closed())

    def test_change_password(self):
        """Every character counts, and the hash is salted yescrypt."""
        password = "correct horse battery"
        hashes = set()
        for name in ("Alice", "Bob"):
            client = self.server.login(name, level=5)
            output = client.run(f"password {PASSWORD} '{password}'")
            self.assertIn("Ok.", output)
            client.quit()
            hashes.add(self.saved_hash(name))
        self.assertEqual(len(hashes), 2, "same password, same hash")
        for value in hashes:
            self.assertRegex(value, r"^\$y\$")

        self.assert_rejected("Alice", PASSWORD)
        self.assert_rejected("Alice", password[:-1])
        self.assert_rejected("Alice", password[:8])
        self.server.login("Alice", password=password)

    def test_wrong_old_password_changes_nothing(self):
        client = self.server.login("Tester", level=5)
        client.send_line("password guess another")
        client.expect("Wrong password")
        self.assertEqual(self.saved_hash("Tester"), PASSWORD_HASH)

    def test_mistyped_confirmation_asks_again(self):
        client = self.server.connect("Newbie")
        client.send_line("Newbie")
        client.expect(r"\(Y/N\)\? ")
        client.send_line("y")
        client.expect("password for Newbie: ")
        client.send_line("long password 1")
        client.expect("retype password: ")
        client.send_line("long password 2")
        client.expect("Passwords don't match")
        client.send_line("long password 3")
        client.expect("retype password: ")
        client.send_line("long password 3")
        client.expect("What is your race")


class RemovedFieldTest(GameTest):
    allowed_bugs = ("Fread_char: no match", "Fread_pet: no match")

    def test_unknown_pet_field_is_skipped(self):
        """The rest of its line must not be read as other fields."""
        pet = PET.replace("Pos  8\n", "Pos  8\nMood Gold 999\n")
        client = self.server.login("Tester", level=60, pet=pet)
        self.assertRegex(client.run("stat mob rex"), r"Gold: 0\b")

    def test_saved_aliases_are_dropped(self):
        """Older player files can contain aliases, which no longer exist."""
        client = self.server.login("Tester", level=7,
                                   extra="Alias gg get all corpse~\n")
        self.assertIn("Huh?", client.run("gg"))
        self.assertIn("level 7,", client.run("score"))
        client.quit()
        saved = self.server.player_path("Tester").read_text("latin-1")
        self.assertNotIn("Alias", saved)


class UnknownEthosTest(GameTest):
    allowed_bugs = ("Fread_ethos: unknown ethos",)

    def test_unknown_saved_ethos_becomes_none(self):
        client = self.server.login("Tester", level=5, extra="Etho wobbly~\n")
        self.assertIn("Ethos: none", client.run("score"))
