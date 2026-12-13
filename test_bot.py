import unittest
from unittest.mock import patch
import bot


class UtilityTests(unittest.TestCase):
    def setUp(self):
        bot.pending.clear()

    def test_menu(self):
        self.assertEqual(len(bot.KEYBOARD["keyboard"]), 3)
        self.assertEqual(bot.reply(1, "/start ad"), bot.WELCOME)
        for tool, (label, prompt) in bot.TOOLS.items():
            self.assertEqual(bot.reply(1, label), prompt)
            self.assertEqual(bot.reply(1, "A   B"), bot.transform(tool, "A   B"))

    def test_count(self):
        self.assertEqual(bot.reply(1, "/count Hi 🌍\nOK"),
                         "Words: 3\nCharacters including spaces: 7\nCharacters without whitespace: 5\nLines: 2")

    def test_spacing(self):
        self.assertEqual(bot.reply(1, "/spaces  A   B\n\n C\tD "), "A B\n\nC D")

    def test_list(self):
        self.assertEqual(bot.reply(1, "/unique Apple\n Pear\nAPPLE \n\npear"), "Apple\nPear")

    def test_isolation(self):
        bot.reply(1, "Clean spacing")
        self.assertIn("Words: 2", bot.reply(2, "a  b"))
        self.assertEqual(bot.reply(1, "a  b"), "a b")
        self.assertIn("Words: 2", bot.reply(1, "a  b"))

    def test_reset(self):
        for cmd in ("/start", "/cancel", "/help"):
            bot.reply(1, "/unique")
            self.assertTrue(bot.reply(1, cmd))
            self.assertNotIn(1, bot.pending)

    def test_bad_input(self):
        for value in (" ", None, "/other"):
            self.assertIn("/help", bot.reply(1, value))

    def test_timeout(self):
        with patch("bot.time.monotonic", side_effect=[0, 601]):
            bot.reply(1, "/spaces")
            self.assertIn("Words:", bot.reply(1, "a b"))

    def test_profile(self):
        self.assertLessEqual(len(bot.ABOUT), 120)
        self.assertLessEqual(len(bot.DESCRIPTION), 512)
        for count in (0, 1):
            responses = {"getMe": {"username": bot.USERNAME, "id": 1},
                         "getWebhookInfo": {"url": ""}, "getMyName": {"name": "248"},
                         "getMyDescription": {"description": ""},
                         "getMyShortDescription": {"short_description": ""},
                         "getMyCommands": [], "getUserProfilePhotos": {"total_count": count}}
            with patch("bot.api", side_effect=lambda method, **kw: responses.get(method, True)) as api:
                bot.configure()
                methods = [call.args[0] for call in api.call_args_list]
                self.assertIn("setMyShortDescription", methods)
                self.assertIn("setMyDescription", methods)
                self.assertNotIn("setMyName", methods)
                self.assertEqual("setMyProfilePhoto" in methods, count == 0)

    def test_wrong_token(self):
        with patch("bot.api", return_value={"username": "another_bot"}) as api:
            with self.assertRaises(SystemExit):
                bot.configure()
            api.assert_called_once_with("getMe")
