"""Playing the game."""

import re

from harness import PET, TIMEOUT, GameTest

VOID = 1                # no exits, so nothing wanders off
TEMPLE = 3001
BAKERY = 3009
ALTAR = 3054            # has the donation pit
JUKEBOX = 3200
LONG_NAME = 8007        # "Corner of Ed Hilldreth Memorial Parkway and Megway"
BAD_TERRAIN = 7426      # its terrain type is -1
MONSTER_ROOM = 3714     # Mud School; has a weak monster


class WorldTest(GameTest):

    def timer(self, client, name):
        return int(re.search(r"Timer: (-?\d+)",
                             client.run(f"stat obj {name}"))[1])

    def test_prompt_codes(self):
        client = self.server.login("Tester", level=60, room=VOID)
        client.run("prompt [%h/%H %e %R %%]")
        self.assertIn("[1000/1000 none 1 %] ", client.run("look"))
        client.run("goto 3001", "prompt [%e]")
        self.assertRegex(client.run("look"), r"\[[NESWUD]+\] ")
        client.run("goto 1", "prompt " + "%r" * 25)
        self.assertIn("The Void" * 25, client.run("look"))

    def test_percent_and_dollar_in_text(self):
        boss = self.server.login("Boss", level=60, room=VOID)
        player = self.server.login("Tester", level=20, room=VOID)
        text = "100%s %n %d $n $$ 50%"
        for command in ("say", "gossip", "music", "tell boss"):
            player.send_line(f"{command} {text}")
            boss.expect(re.escape(text))
        player.run("title " + text)
        self.assertIn(text, boss.run("who"))
        player.run("log")
        boss.run("log tester")
        player.run("say " + text)
        self.assertIn(f"Log Tester: say {text}", self.server.log())

    def test_prompts_end_with_go_ahead(self):
        client = self.server.login("Tester", level=5)
        client.run("look")
        before = client.prompts
        client.run("look", "look")
        self.assertGreaterEqual(client.prompts, before + 2)

    def test_movement(self):
        client = self.server.login("Tester", room=TEMPLE)
        self.assertIn("altar", client.run("north").lower())
        self.assertIn("Temple Of Mota", client.run("south", "look"))

    def test_leave_room_with_invalid_terrain(self):
        client = self.server.login("Tester", level=20, room=BAD_TERRAIN)
        self.assertIn("999/1000 movement", client.run("north", "score"))

    def test_players_can_talk(self):
        alice = self.server.login("Alice", room=TEMPLE)
        bob = self.server.login("Bob", room=TEMPLE)
        alice.run("say hello there")
        bob.expect("Alice says? 'hello there'")
        bob.run("tell alice hi yourself")
        alice.expect("Bob tells you 'hi yourself'")

    def test_kill_a_monster(self):
        # Affects 18 and 19 are hit roll and damage roll, to keep this short.
        client = self.server.login(
            "Tester", level=20, room=MONSTER_ROOM,
            extra="Affc 'bless' 0 20 500 100 18 0\n"
                  "Affc 'bless' 0 20 500 100 19 0\n")
        client.send_line("kill monster")
        client.expect("monster is DEAD")
        self.assertIn("corpse of the wimpy", client.run("look"))

    def test_kill_with_a_spell(self):
        """The code after a spell still looks at the dead victim."""
        client = self.server.login("Tester", level=60, room=MONSTER_ROOM,
                                   skills=["acid blast"])
        self.assertIn("monster is DEAD",
                      client.run("cast 'acid blast' monster"))
        self.assertIn("corpse of the wimpy", client.run("look"))

    def test_player_death(self):
        """Dying also removes the player's pet."""
        boss = self.server.login("Boss", level=60, room=TEMPLE)
        victim = self.server.login("Victim", level=20, room=TEMPLE, pet=PET)
        self.assertIn("kitten", victim.run("look"))
        boss.run("slay victim")
        victim.expect("in cold blood")
        victim.run("wake")
        self.assertNotIn("kitten", victim.run("look"))
        self.assertNotIn("kitten", boss.run("look"))
        victim.quit()

    def test_followers_of_followers_move_once(self):
        """A follower's own follower used to drag it along a second time."""
        alice = self.server.login("Alice", room=TEMPLE)
        # The room's list is newest first: Bob, then his follower Carol.
        carol = self.server.login("Carol", room=TEMPLE)
        bob = self.server.login("Bob", room=TEMPLE)
        bob.run("follow alice")
        carol.run("follow bob")
        alice.run("south")
        carol.expect("You follow Bob")
        here = alice.run("look")
        self.assertIn("Bob", here)
        self.assertIn("Carol", here)

    def test_chain_lightning_stops_when_the_caster_dies(self):
        """The bolt used to carry on in the room the dead caster woke up in."""
        client = self.server.login(
            "Tester", level=40, room=MONSTER_ROOM, skills=["chain lightning"],
            extra="HMV  1 1000 1000 1000 1000 1000\n")
        client.send_line("cast 'chain lightning' monster")
        client.expect("You have been KILLED")
        self.assertNotIn("bolt", client.run("look"))

    def test_cast_a_spell(self):
        client = self.server.login("Tester", level=20, skills=["armor"])
        self.assertIn("protecting you", client.run("cast armor"))
        self.assertIn("armor", client.run("affects"))

    def test_flag_sets_offensive_flags(self):
        client = self.server.login("Tester", level=60, room=BAKERY, pet=PET)
        client.run("flag mob rex off + bash dodge")
        self.assertRegex(client.run("stat mob rex"), r"Offense:.* bash dodge")
        client.run("flag mob rex off - bash")
        self.assertNotRegex(client.run("stat mob rex"), r"Offense:.* bash")
        self.assertIn("can't be set on PCs",
                      client.run("flag char tester off + bash"))

    def test_flag_prefers_exact_names(self):
        client = self.server.login("Tester", level=60, room=BAKERY, pet=PET)
        client.run("flag mob rex imm + light")
        self.assertRegex(client.run("stat mob rex"), r"Immune:.* light\b")
        self.assertNotIn("lightning", client.run("stat mob rex"))

        # stat does not show noclan itself.
        client.run("flag char tester comm + noclan")
        self.assertNotIn("no_auction", client.run("stat mob tester"))
        client.run("flag char tester comm + noauction")
        self.assertIn("no_auction", client.run("stat mob tester"))

    def test_flag_refuses_protected_flags(self):
        client = self.server.login("Tester", level=60)
        client.run("flag char tester plr + permit")
        for change in ("+ npc", "- npc", "= npc", "npc", "+ permit holylight"):
            self.assertIn("You can't change the",
                          client.run(f"flag char tester plr {change}"))
        self.assertNotIn("holy_light", client.run("stat mob tester"))

        # Setting other flags keeps the protected ones.
        client.run("holylight", "flag char tester plr = permit")
        self.assertIn("holy_light", client.run("stat mob tester"))

    def fight_sailor(self, dam_mod):
        """Return the damage verbs of a sailor who normally hits for 28-31."""
        boss = self.server.login("Boss", level=60, room=VOID)
        player = self.server.login("Tester", level=20, room=VOID)
        # Players can't attack him while he is a trainer.
        boss.run("load mob 3007", "flag mob sailor act = sentinel",
                 "flag mob sailor off = kick",
                 f"set char sailor dammod {dam_mod}")
        player.send_line("kill sailor")
        verbs = []
        while len(verbs) < 12:
            match = player.expect(r"sailor's beating (.+?) you[.!]")
            verbs += re.findall(r"sailor's beating (.+?) you[.!]", match)
        return player, set(verbs)

    def test_normal_mob_damage(self):
        _, verbs = self.fight_sailor(100)
        self.assertTrue(verbs & {"decimates", "devastates"}, verbs)

    def test_doubled_mob_damage(self):
        """Hits of 56-62, or 44-48 if they were doubled too early."""
        _, verbs = self.fight_sailor(200)
        self.assertTrue(verbs & {"MANGLES", "*** DEMOLISHES ***"}, verbs)
        self.assertFalse(verbs & {"decimates", "devastates", "maims",
                                  "MUTILATES", "DISEMBOWELS", "DISMEMBERS"})

    def test_mob_that_deals_no_damage(self):
        player, verbs = self.fight_sailor(0)
        self.assertEqual(verbs, {"misses"})
        self.assertIn("1000/1000 hit", player.run("score"))

    def test_damage_modifier_is_only_for_physical_hits(self):
        boss = self.server.login("Boss", level=60, room=VOID)
        player = self.server.login("Tester", level=20, room=VOID)
        boss.run("load mob 3007", "set char sailor dammod 0",
                 "flag mob sailor off = kick", "switch sailor")
        for _ in range(6):
            boss.run("cast 'acid blast' tester", "kick")
        text = player.run("score")
        spells = re.findall(r"sailor's acid blast (.+?) you[.!]", text)
        kicks = re.findall(r"sailor's kick (.+?) you[.!]", text)
        self.assertTrue(spells and kicks, text)
        self.assertNotIn("misses", spells)
        self.assertEqual(set(kicks), {"misses"})

    def test_mob_experience_modifier(self):
        """The random part of the reward keeps these ranges apart."""
        boss = self.server.login("Boss", level=60, room=VOID)
        player = self.server.login("Tester", level=20, room=VOID,
                                   skills=["hand to hand"])
        for percent, low, high in ((100, 33, 62), (50, 16, 31), (200, 66, 124),
                                   (0, 0, 0)):
            boss.run("load mob 3090", "set char kitten level 30",
                     "flag mob kitten off = kick",
                     f"set char kitten expmod {percent}")
            player.send_line("kill kitten")
            text = player.expect(r"You receive (\d+) experience points")
            gained = int(re.search(r"You receive (\d+)", text)[1])
            self.assertTrue(low <= gained <= high, (percent, gained))

    def test_modifier_fields(self):
        client = self.server.login("Tester", level=60, room=BAKERY, pet=PET)
        self.assertIn("Dam Mod: 100%  Exp Mod: 100%",
                      client.run("stat mob rex"))
        self.assertIn("range is 0 to 200", client.run("set char rex dammod 201"))
        self.assertIn("range is 0 to 200", client.run("set char rex expmod -1"))
        self.assertIn("Only on NPCs", client.run("set char tester dammod 50"))
        self.assertNotIn("Dam Mod", client.run("stat mob tester"))
        client.run("set char rex dammod 150", "set char rex expmod 25")
        client.quit()
        client = self.server.login("Tester")
        self.assertIn("Dam Mod: 150%  Exp Mod: 25%", client.run("stat mob rex"))

    def test_gate_to_own_pet(self):
        client = self.server.login("Tester", level=60, room=BAKERY,
                                   skills=["gate"], pet=PET)
        # The pet can resist the spell.
        for _ in range(10):
            if "step through a gate" in client.run("cast gate rex"):
                break
        else:
            self.fail("could not cast gate")
        self.assertIn("kitten", client.run("look"))

    def test_mobs_assist_when_arriving_after_a_player(self):
        boss = self.server.login("Boss", level=60)
        boss.run("load mob 9308", "load mob 9308")
        player = self.server.login("Tester", level=30, room=VOID)
        # The mobs are older than the player, but enter the room later.
        boss.run(f"transfer andromeda {VOID}", f"transfer andromeda {VOID}")
        player.send_line("kill andromeda")
        player.expect("Andromeda screams and attacks")

    def test_typed_text_is_not_a_message_template(self):
        # '$p' means an object in the server's own messages.
        boss = self.server.login("Boss", level=60)
        boss.run("wiznet on", "wiznet spam", "wiznet secure", "log all")
        player = self.server.login("Tester", level=5)
        player.run(*["say $p $P"] * 30)
        self.assertIn("spam", boss.run("look"))
        boss.run("force tester say $p $P")
        self.assertIn("forces you to 'say $p $P'", player.run("look"))

    def test_farsight(self):
        client = self.server.login("Tester", level=60, skills=["farsight"])
        client.run("load mob 3060")
        for _ in range(10):
            if "cityguard, right here" in client.run("cast farsight"):
                break
        else:
            self.fail("did not see the cityguard")

    def test_negative_vnums(self):
        client = self.server.login("Tester", level=60)
        for command in ("goto -1", "at -1 look", "load mob -1", "load obj -5"):
            self.assertRegex(client.run(command), "No such|no such|has that vnum")

    def test_set_refuses_an_unknown_spell(self):
        client = self.server.login("Tester", level=60)
        client.run("load obj 3041")
        self.assertIn("not valid", client.run("set obj potion v3 99999"))
        self.assertIn("Saving.", client.run("save"))

    def test_long_extra_description(self):
        client = self.server.login("Tester", level=60)
        client.run("load obj 3022", "string obj sword ed blade " + "x" * 228)
        self.assertIn("x" * 228, client.run("look blade"))

    def test_jukebox(self):
        client = self.server.login("Tester", level=60, room=VOID)
        client.run("load obj %d" % JUKEBOX, "drop juke")
        titles = client.run("scroll 0", "play list")
        self.assertIn("Never Split the Party", titles)
        self.assertIn("Out of Spells", titles)
        client.send_line("play never split")
        client.expect("starts playing The Rusty Flagons, Never Split the Party")
        client.expect("bops: 'The hallway forked to left and right")
        client.send_line("play loud moonwell")
        client.expect("Music: Lady Wren, Moonwell")

    def test_buy_from_a_shop(self):
        client = self.server.login("Tester", level=5, room=BAKERY)

        def money():
            gold, silver = re.search(
                r"(\d+) gold, (\d+) silver", client.run("worth")).groups()
            return int(silver) + 100 * int(gold)

        before = money()
        self.assertIn("You buy", client.run("buy bread"))
        self.assertIn("bread", client.run("inventory"))
        self.assertLess(money(), before)

    def test_put_all_in_pit_sets_decay_timer(self):
        client = self.server.login("Tester", level=60, room=ALTAR)
        client.run("load obj 3022", "put all.long pit")
        self.assertGreater(self.timer(client, "long"), 0)
        client.run("get long pit")
        self.assertEqual(self.timer(client, "long"), 0)

    def test_pit_does_not_make_temporary_items_permanent(self):
        client = self.server.login("Tester", level=60, room=ALTAR)
        client.run("load obj 3060", "set obj jerkin timer 40",
                   "put all.jerkin pit", "get jerkin pit")
        # A game hour may pass during the test.
        self.assertIn(self.timer(client, "jerkin"), (39, 40))

    def test_long_output_is_paged(self):
        client = self.server.login("Tester", level=5)
        client.run("scroll 10")
        client.send_line("help diku")
        client.expect("Hit Return to continue")
        client.send_line("")
        client.expect("University of Copenhagen")

    def test_spell_and_skill_lists(self):
        client = self.server.login(
            "Tester", level=20, skills=["armor", "fireball", "dagger"])
        spells = client.run("spells all")
        self.assertRegex(spells, r"Level  \d: armor +\d+ mana")
        self.assertRegex(spells, r"Level 22: fireball +n/a")
        self.assertRegex(client.run("skills all"), r"Level  1: dagger +100%")


class LeakTest(GameTest):
    """The checking build reports leaks when the server shuts down."""
    may_exit = True

    def test_switch_after_losing_link_while_switched(self):
        for name in ("Alice", "Bob"):
            client = self.server.login(name, level=60, room=VOID)
            if name == "Alice":
                client.run("load mob 9308")
            client.run("switch andromeda")
            client.close()
        boss = self.server.login("Boss", level=60)
        boss.send_line("shutdown")
        boss.expect_closed()
        self.assertEqual(self.server.process.wait(TIMEOUT), 0)


class LongTextTest(GameTest):
    pulse_ms = 2            # these need a lot of commands

    def test_very_long_list_without_paging(self):
        client = self.server.login("Tester", level=60, room=VOID)
        for _ in range(30):     # the server hangs up on too much input
            client.run(*["load mob 3060"] * 10)
        client.run("scroll 0")
        client.send_line("mwhere cityguard")
        output = client.expect(r"  1\) \[")
        output += client.expect(r"Hit Return to continue|\dmv> ")
        self.assertIn("Hit Return", output)     # over the limit for one page
        while "Hit Return" in output[-40:]:
            client.send_line()
            output += client.expect(r"Hit Return to continue|\dmv> ")
        numbers = [int(n) for n in re.findall(r"(\d+)\) \[", output)]
        self.assertGreaterEqual(len(numbers), 300)
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))

    def test_saved_tells_are_limited(self):
        boss = self.server.login("Boss", level=60)
        player = self.server.login("Tester", level=5)
        player.run("afk", "scroll 0")
        boss.run("tell tester first")
        for _ in range(30):
            boss.run(*["tell tester " + "x" * 200] * 4)
        output = player.run("replay")
        self.assertIn("Boss tells you 'first'", output)
        self.assertIn(output.count("Boss tells you"), range(50, 90))
        self.assertIn("no tells", player.run("replay"))

    def test_long_names_in_a_death(self):
        boss = self.server.login("Boss", level=60, room=LONG_NAME)
        victim, killer = "v" * 230, "k" * 230
        boss.run("holylight", "wiznet on", "wiznet mobdeaths",
                 "load mob 9308", "string mob andromeda name v",
                 "string mob v short " + victim,
                 "load mob 9308", "string mob andromeda name k",
                 "string mob k short " + killer,
                 "set char k level 60", "set char k str 25")
        boss.send_line("force k kill v")
        boss.expect(f"(?i){victim} got toasted by {killer} at Corner of Ed Hilldreth")
