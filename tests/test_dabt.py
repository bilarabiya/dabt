import json
import os
import pty
import select
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1]))
from dabt import cli, page, screen
from dabt.checks import fonts, keyboard
from dabt.cli import MARK
from dabt.result import BAD, GOOD, NOTE, Result

ROOT = Path(__file__).parents[1]


class Home(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix="dabt-test-"))
        self.addCleanup(shutil.rmtree, self.home)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "GIT_", "FONTCONFIG"))}
        self.env.update(HOME=str(self.home), GIT_CONFIG_NOSYSTEM="1", PYTHONPATH=str(ROOT), PYTHONDONTWRITEBYTECODE="1")
        self.env["XDG_CACHE_HOME"] = str(Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")))
        mine = Path.home() / ".local/share/fonts"
        if mine.exists():
            (self.home / ".local/share").mkdir(parents=True)
            (self.home / ".local/share/fonts").symlink_to(mine)

    def dabt(self, *args):
        done = subprocess.run([sys.executable, "-m", "dabt", *args], env=self.env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(done.stderr, "")
        return done.returncode, done.stdout

    def files(self):
        return {
            str(p.relative_to(self.home)): (p.read_bytes() if p.is_file() else None)
            for p in self.home.rglob("*")
            if ".local/share" not in str(p) and str(p.relative_to(self.home)) not in (".local", ".local/state")
        }

    def git(self, *args):
        return subprocess.run(["git", "config", "--global", *args], env=self.env, capture_output=True, text=True, cwd="/").stdout.strip()

    def view(self, *names):
        styles = ("", ":bold", ":italic")
        return [
            subprocess.run(["fc-match", "-f", "%{file}", f"{n}:lang=en{s}"], env=self.env, capture_output=True, text=True).stdout
            for n in names for s in styles
        ]


class Whole(Home):
    def test_looking_changes_nothing(self):
        before = self.files()
        code, text = self.dabt("--ar")
        self.assertEqual(code, 1)
        self.assertIn("تظهر أرقاما في git", text)
        self.assertEqual(self.files(), before)

    def test_fix_then_again_then_undo(self):
        (self.home / ".gitconfig").write_text("[user]\n\tname = someone\n# note\n")
        before = self.files()
        english = self.view("monospace", "serif", "sans-serif", "Arial", "Courier New")
        code, text = self.dabt("fix", "--yes", "--ar")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.git("core.quotepath"), "false")
        self.assertEqual(self.view("monospace", "serif", "sans-serif", "Arial", "Courier New"), english)
        code, text = self.dabt("--ar")
        self.assertEqual(code, 0, text)
        fixed = self.files()
        self.assertEqual(self.dabt("fix", "--yes", "--ar")[0], 0)
        self.assertEqual(self.files(), fixed)
        self.assertEqual(self.dabt("undo", "--ar")[0], 0)
        self.assertEqual(self.files(), before)

    def test_undo_removes_a_settings_file_that_was_not_there(self):
        before = self.files()
        self.dabt("fix", "--yes", "--ar")
        self.assertIn(".gitconfig", self.files())
        self.dabt("undo", "--ar")
        self.assertEqual(self.files(), before)

    def test_undo_keeps_what_the_person_added_later(self):
        (self.home / ".gitconfig").write_text("[core]\n\tquotepath = true\n")
        self.dabt("fix", "--yes", "--ar")
        self.git("user.name", "later")
        self.dabt("undo", "--ar")
        self.assertEqual(self.git("user.name"), "later")
        self.assertEqual(self.git("core.quotepath"), "true")

    def test_undo_respects_a_later_choice(self):
        self.dabt("fix", "--yes", "--ar")
        self.git("core.quotepath", "true")
        self.dabt("undo", "--ar")
        self.assertEqual(self.git("core.quotepath"), "true")

    def test_linked_settings_stay_linked(self):
        real = self.home / "dots"
        real.mkdir()
        (real / "gitconfig").write_text("[user]\n\tname = someone\n")
        (self.home / ".gitconfig").symlink_to(real / "gitconfig")
        before = self.files()
        self.dabt("fix", "--yes", "--ar")
        self.assertTrue((self.home / ".gitconfig").is_symlink())
        self.assertIn("quotepath", (real / "gitconfig").read_text())
        self.dabt("undo", "--ar")
        self.assertTrue((self.home / ".gitconfig").is_symlink())
        self.assertEqual(self.files(), before)

    def test_saved_settings_are_private(self):
        self.dabt("fix", "--yes", "--ar")
        saved = self.home / ".local/state/dabt/changes.json"
        self.assertEqual(saved.stat().st_mode & 0o777, 0o600)

    def test_without_a_person_it_changes_nothing(self):
        before = self.files()
        self.assertEqual(self.dabt("fix", "--ar")[0], 2)
        self.assertEqual(self.files(), before)

    def test_own_font_rule_wins_and_is_untouched(self):
        if BAD not in self.states():
            self.skipTest("fonts are already right here")
        conf = self.home / ".config/fontconfig/fonts.conf"
        conf.parent.mkdir(parents=True)
        conf.write_text(
            '<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd"><fontconfig>'
            '<match target="pattern"><edit name="family" mode="prepend_first" binding="strong">'
            "<string>FreeSerif</string></edit></match></fontconfig>"
        )
        before = conf.read_bytes()
        code, text = self.dabt("--ar")
        self.assertIn("FreeSerif", text)
        self.dabt("fix", "--yes", "--ar")
        self.assertEqual(conf.read_bytes(), before)

    def test_a_system_rule_for_arabic_users_does_not_hide_the_fault(self):
        have = subprocess.run(["fc-list", "-f", "%{family[0]}\n"], env=self.env, capture_output=True, text=True).stdout.splitlines()
        if "Noto Sans Arabic" not in have or "DejaVu Sans Mono" not in have:
            self.skipTest("needs Noto Sans Arabic and DejaVu Sans Mono")
        conf = self.home / "system.conf"
        conf.write_text(
            '<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd"><fontconfig>'
            '<include>/etc/fonts/fonts.conf</include>'
            '<match><test name="lang"><string>ar</string></test><test name="family"><string>monospace</string></test>'
            '<edit name="family" mode="prepend"><string>Noto Sans Arabic</string></edit></match></fontconfig>'
        )
        self.env.update(FONTCONFIG_FILE=str(conf), LC_ALL="", LANG="ar_EG.UTF-8", FC_LANG="ar")
        shown = lambda: subprocess.run(["fc-match", "-f", "%{family[0]}", "monospace"], env=self.env, capture_output=True, text=True).stdout
        if shown() in ("DejaVu Sans Mono", "Kawkab Mono"):
            self.skipTest("a good font comes first here")
        self.assertIn("✗ الخط الثابت", self.dabt("--ar")[1])
        code, text = self.dabt("fix", "--yes", "--ar")
        self.assertEqual(code, 0, text)
        self.assertIn("✓ الخط الثابت: العربية بخط DejaVu Sans Mono", self.dabt("--ar")[1])
        self.assertNotIn(shown(), ("Noto Sans Arabic", "Vazirmatn"))

    def test_a_rule_for_arabic_only_is_noticed(self):
        have = subprocess.run(["fc-list", "-f", "%{family[0]}\n"], env=self.env, capture_output=True, text=True).stdout.splitlines()
        if "Noto Sans Arabic" not in have or not {"Kawkab Mono", "DejaVu Sans Mono"} & set(have):
            self.skipTest("needs Noto Sans Arabic and a fixed width Arabic font")
        conf = self.home / ".config/fontconfig/fonts.conf"
        conf.parent.mkdir(parents=True)
        rule = (
            '<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd"><fontconfig>'
            '<match target="pattern"><test name="lang" compare="contains"><string>ar</string></test>%s'
            '<edit name="family" mode="prepend" binding="strong"><string>Noto Sans Arabic</string></edit></match></fontconfig>'
        )
        conf.write_text(rule % "")
        before = conf.read_bytes()
        code, text = self.dabt("--ar")
        self.assertIn("✗ الخط الثابت", text)
        code, text = self.dabt("fix", "--yes", "--ar")
        self.assertEqual(code, 1, text)
        self.assertIn("fonts.conf", text)
        self.assertEqual(conf.read_bytes(), before)
        ours = self.home / ".config/fontconfig/conf.d/60-dabt.conf"
        self.assertNotIn("monospace", ours.read_text() if ours.exists() else "")
        conf.write_text(rule % '<test name="family" qual="all" compare="not_eq"><string>monospace</string></test>')
        code, text = self.dabt("fix", "--yes", "--ar")
        self.assertNotIn("✗ الخط الثابت", self.dabt("--ar")[1])

    def states(self):
        return [BAD if line.startswith("✗ ") and "git" not in line else "" for line in self.dabt("--ar")[1].splitlines()]

    def talk(self, args, answers):
        parent, child = pty.openpty()
        bin = self.home / "bin"
        bin.mkdir(exist_ok=True)
        (bin / "xdg-open").write_text(f'#!/bin/sh\ncp "$1" {self.home}/opened.html; rm "$1"\n')
        (bin / "xdg-open").chmod(0o755)
        self.env["PATH"] = f"{bin}:{self.env['PATH']}"
        run = subprocess.Popen([sys.executable, "-m", "dabt", *args], env=self.env, stdin=child, stdout=child, stderr=child)
        os.close(child)
        text = b""
        waiting = list(answers)
        end = time.time() + 30
        while time.time() < end:
            if not select.select([parent], [], [], 0.3)[0]:
                if run.poll() is not None:
                    break
                if waiting:
                    os.write(parent, waiting.pop(0).encode() + b"\n")
                continue
            try:
                text += os.read(parent, 4096)
            except OSError:
                break
        code = run.wait(10)
        os.close(parent)
        return code, text.decode()

    def test_good_terminal_gets_arabic(self):
        code, text = self.talk([], ["y"])
        self.assertIn("العربية على حاسوبك", text)
        self.assertIn("الطرفية تعرض العربية", text)
        self.assertFalse((self.home / "opened.html").exists())

    def test_bad_terminal_gets_english_and_a_page(self):
        self.env["DISPLAY"] = ":0"
        before = self.files()
        code, text = self.talk([], ["what", "n", "n"])
        self.assertIn("Arabic on your computer", text)
        self.assertIn("beside the one you have", text)
        self.assertIn("Left as it was", text)
        for _ in range(50):
            if (self.home / "opened.html").exists() and (self.home / "opened.html").read_text().endswith("</html>"):
                break
            time.sleep(0.1)
        after = {name: data for name, data in self.files().items() if name != "opened.html" and not name.startswith("bin")}
        self.assertEqual(list(json.loads(after.pop(".local/state/dabt/terminals.json")).values()), [False])
        self.assertIsNone(after.pop(".local/state/dabt"))
        self.assertEqual(after, before)
        self.assertNotIn("Is this joined", self.talk([], ["n"])[1])
        self.assertIn("Is this joined", self.talk(["--ask"], ["y"])[1])
        self.dabt("undo")
        self.assertFalse((self.home / ".local/state/dabt").exists())
        self.assertIn("العربية تظهر أرقاما", (self.home / "opened.html").read_text())

    def test_saying_no_changes_nothing(self):
        code, text = self.talk(["fix"], ["y", "لا", "لا", "لا", "لا"])
        self.assertIn("تركته كما هو", text)
        self.assertNotIn(".gitconfig", self.files())
        self.assertEqual([p.name for p in (self.home / ".local/state/dabt").iterdir()], ["terminals.json"])


class Parts(unittest.TestCase):
    def test_letters(self):
        self.assertTrue(fonts.covers("20-7e 600-6ff"))
        self.assertFalse(fonts.covers("20-7e 621-63a 641-649"))
        self.assertFalse(fonts.covers(""))

    def test_an_uneven_font_for_everyone_is_noticed(self):
        def run(*command):
            if command[0] == "fc-list":
                return "Vazirmatn\nDejaVu Sans Mono"
            english = "FC_LANG=en" in command
            if "-s" in command:
                return "Vazirmatn\t621-64a"
            return "Noto Sans Mono" if english else "Vazirmatn"
        with mock.patch.object(fonts, "run", run), mock.patch.object(fonts, "has", lambda name: True):
            found = [result for result in fonts.look() if "الخط الثابت" in result.arabic]
        self.assertEqual([result.state for result in found], [BAD])
        self.assertIn("DejaVu Sans Mono", found[0].arabic)

    def test_uneven_font_is_not_for_gnome_terminals(self):
        with mock.patch.object(fonts, "has", lambda name: name == "ptyxis"):
            self.assertFalse(fonts.suits("monospace", "Kawkab Mono", "Noto Sans Mono"))
            self.assertTrue(fonts.suits("monospace", "DejaVu Sans Mono", "Noto Sans Mono"))
        with mock.patch.object(fonts, "has", lambda name: False):
            self.assertTrue(fonts.suits("monospace", "Kawkab Mono", "Noto Sans Mono"))

    def test_rule_escapes_names(self):
        self.assertIn("A &amp; B", fonts.rule({"serif": ("A & B", "C")}))

    def test_page_escapes(self):
        text = page.build([Result(BAD, "<script>", "x")], MARK)
        self.assertNotIn("<script>", text)

    def test_unknown_width_means_a_normal_one(self):
        original = sys.stdout, cli.shutil
        self.addCleanup(lambda: (setattr(sys, "stdout", original[0]), setattr(cli, "shutil", original[1])))
        sys.stdout = SimpleNamespace(isatty=lambda: True)
        cli.shutil = SimpleNamespace(get_terminal_size=lambda: os.terminal_size((0, 0)))
        text = cli.wrap("a " * 30)
        sys.stdout = original[0]
        self.assertNotIn("\n", text)

    def test_page_shows_the_command(self):
        text = page.build([Result(NOTE, "خط", "x", command="sudo x -S y")], MARK)
        self.assertIn("<code>sudo x -S y</code>", text)

    def test_long_lines_break_between_words(self):
        original = sys.stdout, cli.shutil
        self.addCleanup(lambda: (setattr(sys, "stdout", original[0]), setattr(cli, "shutil", original[1])))
        sys.stdout = SimpleNamespace(isatty=lambda: True)
        cli.shutil = SimpleNamespace(get_terminal_size=lambda: os.terminal_size((30, 10)))
        text = "لوحة المفاتيح ليس فيها العربية، أضفها من إعدادات سطح المكتب"
        lines = cli.wrap(text).splitlines()
        sys.stdout = original[0]
        self.assertGreater(len(lines), 1)
        self.assertEqual(" ".join(lines), text)
        self.assertLessEqual(max(map(len, lines)), 30)

    def test_keyboard_layouts(self):
        original = keyboard.run, keyboard.has
        self.addCleanup(lambda: (setattr(keyboard, "run", original[0]), setattr(keyboard, "has", original[1])))
        keyboard.has = lambda name: name == "gsettings"
        keyboard.run = lambda *a: "[('xkb', 'us'), ('xkb', 'ara+azerty')]"
        self.assertIn("ara", keyboard.layouts())
        keyboard.run = lambda *a: "@a(ss) []"
        self.assertNotIn("ara", keyboard.layouts())

    def test_lam_alef_key(self):
        plain = {"DISPLAY": ":0", "LANG": "ar_EG.UTF-8"}
        for more, state in (
            ({}, NOTE),
            ({"GTK_IM_MODULE": "xim"}, GOOD),
            ({"XMODIFIERS": "@im=none"}, NOTE),
            ({"GTK_IM_MODULE": "ibus"}, None),
            ({"XMODIFIERS": "@im=fcitx"}, None),
            ({"WAYLAND_DISPLAY": "wayland-0"}, None),
            ({"XDG_SESSION_TYPE": "wayland"}, None),
            ({"XDG_CURRENT_DESKTOP": "ubuntu:GNOME"}, None),
            ({"DISPLAY": ""}, None),
            ({"LANG": "C"}, None),
            ({"LC_ALL": "C"}, None),
        ):
            with mock.patch.dict(os.environ, {**plain, **more}, clear=True):
                found = keyboard.lam()
            self.assertEqual([r.state for r in found], [state] if state else [], more)
            self.assertEqual([r.command for r in found if r.state == NOTE], ["export GTK_IM_MODULE=xim"] * (state == NOTE))


class TheTerminal(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        held = mock.patch.dict(os.environ, {"XDG_STATE_HOME": self.home.name, "TERM": "xterm", "VTE_VERSION": "8400"})
        held.start()
        self.addCleanup(held.stop)
        for name in ("TMUX", "STY"):
            os.environ.pop(name, None)

    def test_an_answer_is_kept_for_the_same_terminal_only(self):
        self.assertIsNone(screen.recall())
        screen.remember(False)
        self.assertIs(screen.recall(), False)
        os.environ["TERM"] = "foot"
        self.assertIsNone(screen.recall())
        screen.remember(True)
        self.assertIs(screen.recall(), True)
        os.environ["TERM"] = "xterm"
        self.assertIs(screen.recall(), False)

    def test_undo_forgets_and_leaves_nothing(self):
        screen.remember(True)
        screen.forget()
        self.assertIsNone(screen.recall())
        self.assertEqual(os.listdir(self.home.name), [])

    def test_a_broken_file_only_means_asking_again(self):
        screen.place().parent.mkdir(parents=True)
        for text in ("{", "[]", '{"TERM=xterm VTE_VERSION=8400": 3}'):
            screen.place().write_text(text)
            self.assertIsNone(screen.recall())

    def test_the_report_opens_only_where_there_is_a_screen(self):
        for name in ("DISPLAY", "WAYLAND_DISPLAY"):
            os.environ.pop(name, None)
        with mock.patch.object(page, "has", return_value=True), mock.patch.object(page.subprocess, "Popen") as opened:
            path, shown = page.show([], {})
            self.addCleanup(os.unlink, path)
            self.assertFalse(shown or opened.called)
            os.environ["DISPLAY"] = ":0"
            path, shown = page.show([], {})
            self.addCleanup(os.unlink, path)
            self.assertTrue(shown and opened.called)


if __name__ == "__main__":
    unittest.main()
