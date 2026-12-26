import contextlib
import hashlib
import io
import os
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
import urllib.error
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1]))
from dabt import VERSION, added, cli, download, myself, page, parts
from dabt.checks import fonts
from dabt.result import BAD, Result
from dabt.parts import font, fuzzy, menu, office, pdf, reader, scan, search, sentence, spelling, terminal, word

OFFICE = """#!/bin/sh
list="$HOME/office-list"
touch "$list"
case "$1" in
  list) while read -r name; do printf 'Identifier: %s\\n' "$name"; done < "$list" ;;
  add) [ -e "$HOME/refuse" ] && exit 1; case "$3" in *imla*) echo io.github.bilarabiya.imla ;; *arabic.oxt) echo io.github.bilarabiya.dabt ;; *) echo io.github.bilarabiya.siyaq ;; esac >> "$list" ;;
  remove) [ -e "$HOME/hold" ] && exit 1; grep -v "^$2$" "$list" > "$list.new"; mv "$list.new" "$list" ;;
esac
exit 0
"""


def packed():
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as file:
        file.writestr("ar.aff", "SET UTF-8\n")
        file.writestr("ar.dic", "1\nكتاب\n")
    return data.getvalue()


def package(folder, programs, others):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as packed:
        for mode, files in ((0o755, programs), (0o644, others)):
            for name, content in files.items():
                member = tarfile.TarInfo(f"{folder}/{name}")
                member.size, member.mode = len(content), mode
                packed.addfile(member, io.BytesIO(content))
    return data.getvalue()


def says(text):
    return f"#!/bin/sh\necho {text}\n".encode()


def terminal_files(program=says("st-arabic 0.9.3")):
    return package("st-arabic", {"st-arabic": program}, {
        "fonts/KawkabMono-Regular.otf": b"font", "terminfo/s/st": b"one", "terminfo/s/st-256color": b"two",
        "licenses/st.txt": b"free", "st-arabic.desktop": b"[Desktop Entry]\nExec=st-arabic\n",
    })


def menu_files():
    return package("dmenu-arabic", {"dmenu-arabic": says("dmenu-5.4"), "stest": says("x"), "dmenu-arabic-run": says("x")}, {"fonts/KawkabMono-Regular.otf": b"font"})


def search_files():
    return package("yusr", {"yusr": says("yusr")}, {"nvim/lua/yusr/init.lua": b"lua", "nvim/plugin/yusr.lua": b"plugin", "licenses/yusr.txt": b"free"})


def scan_files(program=says("kashf 0.1.1")):
    return package("kashf", {"kashf": program}, {"LICENSE": b"free", "LICENSES/CC-BY-SA-4.0.txt": b"free"})


def pdf_files(program=says("naskh 0.2.2")):
    return package("naskh", {"naskh": program}, {"LICENSE": b"free", "NOTICES.txt": b"free"})


def reader_files(content=b"library"):
    return package("poppler-arabic", {"libpoppler-glib.so.8": content, "libokular-arabic.so": b"beside"}, {"licenses/poppler.txt": b"free"})


def font_files():
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as file:
        for name in font.WANTED:
            file.writestr("dejavu-fonts-ttf-2.37/" + name, name)
    return data.getvalue()


def tiny_font(family):
    text = family.encode("utf-16-be")
    names = struct.pack(">9H", 0, 1, 18, 3, 1, 0x409, 1, len(text), 0) + text
    head = b"\0" * 54
    tables, place, directory, body = {b"head": head, b"name": names}, 12 + 32, b"", b""
    for tag, data in tables.items():
        directory += struct.pack(">4s3I", tag, word.checksum(data), place + len(body), len(data))
        body += data + b"\0" * (-len(data) % 4)
    return struct.pack(">I4H", 0x10000, 2, 32, 1, 0) + directory + body


def word_files():
    named = {f"fonts/{name}-Regular.ttf": tiny_font(name) for name in (*word.STANDS_FOR, "QiyasArabic")}
    return package("qiyas-0.1.0", {}, {**named, word.RULES: b"<fontconfig/>", "OFL.txt": b"free", "install.py": b"other"})


READY = {word: word_files, font: font_files, reader: reader_files, terminal: terminal_files, menu: menu_files, search: search_files, fuzzy: lambda: package("qatf", {"qatf": says("0.76.0 arabic")}, {}), scan: scan_files, pdf: pdf_files}


class Parts(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix="dabt-test-"))
        self.addCleanup(shutil.rmtree, self.home)
        self.tools = Path(tempfile.mkdtemp(prefix="dabt-tools-"))
        self.addCleanup(shutil.rmtree, self.tools)
        for name in ("sh", "touch", "grep", "mv"):
            (self.tools / name).symlink_to(shutil.which(name))
        self.files = {spelling.DICTIONARY[0]: packed(), spelling.EXTENSION[0]: b"office", spelling.VIM[0]: b"vim", sentence.FILE: b"sentence", **{part.FILE: make() for part, make in READY.items()}}
        self.files["__init__.py"] = f'VERSION = "{VERSION}"\n'.encode()
        self.online = True
        self.enter(mock.patch.dict(os.environ, {"HOME": str(self.home), "PATH": str(self.tools)}, clear=True))
        self.enter(mock.patch.object(office, "PLACES", ()))
        self.enter(mock.patch.object(spelling, "SYSTEM", ()))
        self.enter(mock.patch.object(download.urllib.request, "urlopen", self.answer))
        digest = lambda name: hashlib.sha256(self.files[name]).hexdigest()
        for name in ("DICTIONARY", "EXTENSION", "VIM"):
            file = getattr(spelling, name)[0]
            self.enter(mock.patch.object(spelling, name, (file, digest(file))))
        self.enter(mock.patch.object(sentence, "CHECKSUM", digest(sentence.FILE)))
        for part in READY:
            self.enter(mock.patch.object(part, "CHECKSUM", digest(part.FILE)))
            self.enter(mock.patch.object(part, "fits", lambda: True))

    def enter(self, patch):
        patch.start()
        self.addCleanup(patch.stop)

    def answer(self, request, timeout):
        self.assertTrue(request.full_url.startswith(("https://github.com/bilarabiya/", "https://github.com/dejavu-fonts/dejavu-fonts/")))
        if not self.online:
            raise urllib.error.URLError("no network")
        return io.BytesIO(self.files[request.full_url.rsplit("/", 1)[1]])

    def program(self, name, text="#!/bin/sh\nexit 0\n"):
        path = self.tools / name
        path.write_text(text)
        path.chmod(0o755)

    def everything(self):
        self.program("unopkg", OFFICE)
        self.program("vim")
        self.program("nvim")
        self.program("firefox")
        (self.home / "office-list").touch()
        (self.home / ".config/libreoffice").mkdir(parents=True, exist_ok=True)

    def dabt(self, *arguments):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main([*arguments, "--ar"])
        return code, out.getvalue()

    def look(self):
        return {str(p.relative_to(self.home)): (os.readlink(p) if p.is_symlink() else p.read_bytes() if p.is_file() else None) for p in self.home.rglob("*")}

    def test_add_again_remove(self):
        self.everything()
        before = self.look()
        code, text = self.dabt("add", "spelling", "سياق", "--yes")
        self.assertEqual(code, 0, text)
        for name in (".local/share/hunspell/ar.dic", ".config/enchant/hunspell/ar.aff", ".vim/spell/ar.utf-8.spl", ".config/nvim/spell/ar.utf-8.spl"):
            self.assertTrue((self.home / name).is_file(), name)
        self.assertEqual((self.home / "office-list").read_text().split(), ["io.github.bilarabiya.imla", "io.github.bilarabiya.dabt", "io.github.bilarabiya.siyaq"])
        after = self.look()
        code, text = self.dabt("add", "spelling", "sentence", "--yes")
        self.assertEqual(code, 0)
        self.assertIn("موجود من قبل", text)
        self.assertEqual(self.look(), after)
        self.assertEqual(self.dabt("remove", "إملاء", "sentence")[0], 0)
        self.assertEqual(self.look(), before)

    def test_undo_removes_parts(self):
        self.everything()
        before = self.look()
        self.dabt("add", "spelling", "sentence", "--yes")
        code, text = self.dabt("undo")
        self.assertEqual(code, 0)
        self.assertNotIn("لا تغييرات", text)
        self.assertEqual(self.look(), before)

    def test_damaged_file_is_refused(self):
        self.everything()
        before = self.look()
        for name in [name for name in self.files if name != "__init__.py"]:
            with self.subTest(name), mock.patch.dict(self.files, {name: b"something else"}):
                part = {part.FILE: name for name, part in parts.ALL.items() if hasattr(part, "FILE")}.get(name, "spelling")
                code, text = self.dabt("add", part, "--yes")
                self.assertEqual(code, 1)
                self.assertIn("ليس الملف المعروف", text)
                self.assertEqual(self.look(), before)

    def test_no_network(self):
        self.everything()
        before = self.look()
        self.online = False
        code, text = self.dabt("add", "spelling", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("تعذر التنزيل", text)
        self.assertEqual(self.look(), before)

    def test_office_refusal_puts_everything_back(self):
        self.everything()
        (self.home / "refuse").touch()
        before = self.look()
        self.assertEqual(self.dabt("add", "spelling", "--yes")[0], 1)
        self.assertEqual(self.look(), before)

    def test_terminal_beside_theirs(self):
        self.program("st")
        before = self.look()
        code, text = self.dabt("add", "طرفية", "--yes")
        self.assertEqual(code, 0, text)
        program = self.home / ".local/share/dabt/st-arabic/st-arabic"
        self.assertTrue(os.access(self.home / ".local/bin/st-arabic", os.X_OK))
        self.assertFalse((self.home / ".local/bin/st").exists())
        self.assertIn(f'Exec="{program}"', (self.home / ".local/share/applications/st-arabic.desktop").read_text())
        self.assertTrue((self.home / ".terminfo/s/st-256color").exists())
        self.assertTrue((self.home / ".local/share/fonts/kawkab-mono/KawkabMono-Regular.otf").exists())
        self.assertEqual(self.dabt("remove", "terminal")[0], 0)
        self.assertEqual(self.look(), before)

    def test_terminal_keeps_their_font_and_terminfo(self):
        self.program("fc-list", "#!/bin/sh\necho /x: Kawkab Mono\n")
        path = self.home / ".terminfo/s/st-256color"
        path.parent.mkdir(parents=True)
        path.write_text("mine")
        before = self.look()
        self.dabt("add", "terminal", "--yes")
        self.assertEqual(path.read_text(), "mine")
        self.assertFalse((self.home / ".local/share/fonts").exists())
        self.dabt("remove", "terminal")
        self.assertEqual(self.look(), before)

    def test_terminal_that_does_not_start_leaves_nothing(self):
        before = self.look()
        self.files[terminal.FILE] = terminal_files(b"#!/bin/sh\nexit 127\n")
        with mock.patch.object(terminal, "CHECKSUM", hashlib.sha256(self.files[terminal.FILE]).hexdigest()):
            code, text = self.dabt("add", "terminal", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("libX11", text)
        self.assertEqual(self.look(), before)

    def test_terminal_is_offered_by_need(self):
        self.assertIn("terminal", parts.choices())
        self.assertEqual(parts.choices(False)[0], "terminal")
        self.assertNotIn("terminal", parts.choices(True))

    def test_the_shared_font_stays_until_the_last_one_leaves(self):
        before = self.look()
        font = self.home / ".local/share/fonts/kawkab-mono/KawkabMono-Regular.otf"
        for first, second in (("terminal", "menu"), ("menu", "terminal")):
            self.assertEqual(self.dabt("add", "terminal", "menu", "--yes")[0], 0)
            self.dabt("remove", first)
            self.assertTrue(font.exists())
            self.dabt("remove", second)
            self.assertEqual(self.look(), before)

    def test_the_font_they_have_is_never_ours(self):
        font = self.home / ".local/share/fonts/kawkab-mono/KawkabMono-Regular.otf"
        font.parent.mkdir(parents=True)
        font.write_bytes(b"font")
        before = self.look()
        self.dabt("add", "terminal", "menu", "--yes")
        self.dabt("remove", "terminal", "menu")
        self.assertEqual(self.look(), before)

    def test_menu_and_fzf_are_offered_to_their_users_only(self):
        self.assertFalse({"menu", "fzf"} & set(parts.choices()))
        self.program("dmenu")
        self.program("fzf")
        self.assertTrue({"menu", "fzf"} <= set(parts.choices()))
        before = self.look()
        self.assertEqual(self.dabt("add", "قائمة", "قطف", "--yes")[0], 0)
        for name in ("dmenu-arabic", "dmenu-arabic-run", "qatf"):
            self.assertTrue(os.access(self.home / ".local/bin" / name, os.X_OK), name)
        for name in ("dmenu", "dmenu_run", "fzf"):
            self.assertFalse((self.home / ".local/bin" / name).exists())
        self.assertEqual(self.dabt("remove", "menu", "fzf")[0], 0)
        self.assertEqual(self.look(), before)

    def test_scanned_books(self):
        self.assertIn("scan", parts.choices())
        before = self.look()
        code, text = self.dabt("add", "كشف", "--yes")
        self.assertEqual(code, 0)
        self.assertIn("book.pdf", text)
        self.assertTrue(os.access(self.home / ".local/bin/kashf", os.X_OK))
        self.assertNotIn("scan", parts.choices())
        self.assertEqual(self.dabt("remove", "scan")[0], 0)
        self.assertEqual(self.look(), before)

    def test_scanned_books_that_cannot_start(self):
        before = self.look()
        self.files[scan.FILE] = scan_files(b"#!/bin/sh\nexit 1\n")
        self.enter(mock.patch.object(scan, "CHECKSUM", hashlib.sha256(self.files[scan.FILE]).hexdigest()))
        self.assertNotEqual(self.dabt("add", "scan", "--yes")[0], 0)
        self.assertEqual(self.look(), before)

    def test_search_with_neovim_and_without(self):
        before = self.look()
        plugin = self.home / ".local/share/nvim/site/pack/dabt/start/yusr/plugin/yusr.lua"
        self.assertEqual(self.dabt("add", "يسر", "--yes")[0], 0)
        self.assertTrue(os.access(self.home / ".local/bin/yusr", os.X_OK))
        self.assertFalse(plugin.exists())
        self.dabt("remove", "search")
        self.program("nvim", "#!/bin/sh\necho NVIM v0.7.2\n")
        self.assertIn("0.9", self.dabt("add", "search", "--yes")[1])
        self.assertFalse(plugin.exists())
        self.dabt("remove", "search")
        self.program("nvim", "#!/bin/sh\necho NVIM v0.10.4-dev\n")
        self.dabt("add", "search", "--yes")
        self.assertTrue(plugin.exists())
        self.dabt("remove", "search")
        self.assertEqual(self.look(), before)

    def test_search_leaves_lazy_users_their_way(self):
        self.program("nvim", "#!/bin/sh\necho NVIM v0.13.0\n")
        (self.home / ".local/share/nvim/lazy").mkdir(parents=True)
        code, text = self.dabt("add", "search", "--yes")
        self.assertIn("lazy = false", text)
        self.assertFalse((self.home / ".local/share/nvim/site").exists())

    def test_debian_is_told_what_is_missing(self):
        self.everything()
        (self.home / "refuse").touch()
        before = self.look()
        with mock.patch.object(office, "families", return_value=["debian"]):
            self.assertIn(office.PYTHON, self.dabt("add", "sentence", "--yes")[1])
            self.assertNotIn(office.PYTHON, self.dabt("add", "spelling", "--yes")[1])
        self.assertEqual(self.look(), before)

    def test_a_dictionary_of_theirs_is_left(self):
        path = self.home / ".local/share/hunspell/ar.dic"
        path.parent.mkdir(parents=True)
        path.write_text("mine")
        before = self.look()
        code, text = self.dabt("add", "spelling", "--yes")
        self.assertIn("موجود من قبل", text)
        self.assertEqual(self.look(), before)

    def test_their_vim_file_is_left(self):
        self.everything()
        path = self.home / ".vim/spell/ar.utf-8.spl"
        path.parent.mkdir(parents=True)
        path.write_text("mine")
        before = self.look()
        code, text = self.dabt("add", "spelling", "--yes")
        self.assertIn("عندك ملف من قبل", text)
        self.assertEqual(path.read_text(), "mine")
        self.dabt("remove", "spelling")
        self.assertEqual(self.look(), before)

    def test_changed_file_is_kept(self):
        self.dabt("add", "spelling", "--yes")
        path = self.home / ".local/share/hunspell/ar.dic"
        path.write_text("changed")
        code, text = self.dabt("remove", "spelling")
        self.assertEqual(code, 1)
        self.assertIn("ar.dic", text)
        self.assertEqual(path.read_text(), "changed")

    def test_extension_that_stays_can_be_removed_later(self):
        self.everything()
        before = self.look()
        self.dabt("add", "sentence", "--yes")
        (self.home / "hold").touch()
        self.assertEqual(self.dabt("remove", "sentence")[0], 1)
        (self.home / "hold").unlink()
        self.assertEqual(self.dabt("remove", "sentence")[0], 0)
        self.assertEqual(self.look(), before)

    def test_update(self):
        self.everything()
        self.assertIn("حديث", self.dabt("update")[1])
        self.dabt("add", "spelling", "--yes")
        with mock.patch.object(spelling, "VERSION", "9"):
            before = self.look()
            self.online = False
            self.assertEqual(self.dabt("update")[0], 1)
            self.assertEqual(self.look(), before)
            self.online = True
            self.assertEqual(parts.old(), ["spelling"])
            self.assertEqual(self.dabt("update")[0], 0)
            self.assertEqual(added.load()["spelling"]["version"], "9")
            self.assertEqual(parts.old(), [])

    def test_an_old_dabt_is_told(self):
        self.dabt("add", "spelling", "--yes")
        self.files["__init__.py"] = b'VERSION = "99.10.0"\n'
        code, text = self.dabt("update")
        self.assertEqual(code, 1)
        self.assertIn("99.10.0", text)
        self.assertIn("git -C", text)
        self.assertNotIn("حديث\n", text)
        with mock.patch.object(spelling, "VERSION", "9"):
            self.dabt("update")
            self.assertEqual(added.load()["spelling"]["version"], "9")

    def test_dabt_from_pipx_renews_itself_first(self):
        self.files["__init__.py"] = b'VERSION = "99.10.0"\n'
        done = []
        with mock.patch.object(myself, "piped", lambda: True), mock.patch.object(myself, "restart", side_effect=SystemExit):
            with mock.patch.object(myself, "upgrade", lambda: done.append(1) or True), self.assertRaises(SystemExit):
                self.dabt("update", "--yes")
            self.assertEqual(done, [1])
            code, text = self.dabt("update")
            self.assertEqual(code, 1)
            self.assertIn("pipx upgrade dabt", text)
            self.assertEqual(done, [1])
            with mock.patch.object(myself, "upgrade", lambda: False):
                self.assertIn("pipx upgrade dabt", self.dabt("update", "--yes")[1])
            with mock.patch.dict(os.environ, {myself.AGAIN: "1"}), mock.patch.object(myself, "upgrade", side_effect=AssertionError):
                code, text = self.dabt("update", "--yes")
            self.assertEqual(code, 1)
            self.assertIn("pipx upgrade dabt", text)

    def test_an_unknown_state_of_dabt_is_never_called_current(self):
        for online, content in ((False, b""), (True, b"<html>"), (True, b'VERSION = "x"\n')):
            self.online = online
            self.files["__init__.py"] = content
            code, text = self.dabt("update")
            self.assertEqual(code, 1)
            self.assertIn("لم أعرف", text)
            self.assertNotIn("وكل ما أضافه", text)

    def test_versions_are_compared_as_numbers(self):
        with mock.patch.object(myself, "VERSION", "0.9.0"):
            self.files["__init__.py"] = b'VERSION = "0.10.0"\n'
            self.assertEqual(myself.newer(), "0.10.0")
            self.files["__init__.py"] = b'VERSION = "0.8.9"\n'
            self.assertIsNone(myself.newer())

    def test_a_system_package_is_left_to_the_system(self):
        self.assertTrue(myself.packaged(Path("/usr/lib/python3.14/site-packages/dabt/myself.py")))
        self.assertFalse(myself.packaged(Path("/usr/local/lib/python3.14/dist-packages/dabt/myself.py")))
        self.assertFalse(myself.packaged(Path("/home/a/.local/share/pipx/venvs/dabt/lib/dabt/myself.py")))
        session = SimpleNamespace(say=lambda word, extra="": said.append(word))
        said = []
        with mock.patch.object(myself, "packaged", lambda: True), mock.patch.object(myself, "newer", side_effect=AssertionError):
            self.assertTrue(cli.renew(session, True))
        self.assertEqual(said, ["packaged"])

    def zathura(self, ldd, name="zathura", part="zathura/libpdf-poppler.so"):
        self.program(name, "#!/bin/sh\necho opened $1\n")
        self.program("ldd", ldd)
        plugin = self.tools / "lib" / part
        plugin.parent.mkdir(parents=True, exist_ok=True)
        plugin.write_bytes(b"x libpoppler-glib.so.8 x")
        self.enter(mock.patch.object(reader, "FOLDERS", (str(self.tools / "lib"),)))

    def test_the_reader(self):
        self.assertNotIn("reader", parts.choices())
        self.zathura('#!/bin/sh\necho "libpoppler-glib.so.8 => $LD_LIBRARY_PATH/libpoppler-glib.so.8 (0x1)"\n')
        self.assertIn("reader", parts.choices())
        before = self.look()
        code, text = self.dabt("add", "قارئ", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("PATH", text)
        link = self.home / ".local/bin/zathura"
        self.assertEqual(subprocess.run([link, "a b.pdf"], capture_output=True, text=True).stdout, "opened a b.pdf\n")
        self.program("ldd", '#!/bin/sh\necho "undefined symbol: poppler_new"\n')
        done = subprocess.run([link, "x.pdf"], capture_output=True, text=True)
        self.assertEqual(done.stdout, "opened x.pdf\n")
        self.assertIn("dabt update", done.stderr)
        self.assertEqual(self.dabt("remove", "reader")[0], 0)
        self.assertEqual(self.look(), before)

    def papers(self, ldd):
        self.zathura(ldd, "papers", "papers/6/backends/libpdfdocument.so")

    def test_papers_and_zathura_together(self):
        good = '#!/bin/sh\necho "libpoppler-glib.so.8 => $LD_LIBRARY_PATH/libpoppler-glib.so.8 (0x1)"\n'
        self.papers(good)
        before = self.look()
        self.assertEqual(self.dabt("add", "papers", "--yes")[0], 0)
        folder = self.home / ".local/bin"
        self.assertEqual([path.name for path in folder.iterdir()], ["papers"])
        self.assertEqual(subprocess.run([folder / "papers", "a.pdf"], capture_output=True, text=True).stdout, "opened a.pdf\n")
        self.zathura(good)
        with mock.patch.object(reader, "VERSION", "9"):
            self.assertEqual(self.dabt("update")[0], 0)
        self.assertEqual({path.name for path in folder.iterdir()}, {"papers", "zathura"})
        self.assertEqual(self.dabt("remove", "reader")[0], 0)
        self.assertEqual(self.look(), before)

    def test_okular_loads_the_part_beside_it(self):
        self.program("okular", "#!/bin/sh\necho opened $1 with $LD_PRELOAD\n")
        self.program("ldd", "#!/bin/sh\necho 'libc.so.6 => /lib/libc.so.6 (0x1)'\n")
        plugin = self.tools / "lib/x86_64-linux-gnu/qt6/plugins/okular_generators/okularGenerator_poppler.so"
        plugin.parent.mkdir(parents=True)
        plugin.write_bytes(b"x libpoppler-qt6.so.3 libOkular6Core.so.3 x")
        self.enter(mock.patch.object(reader, "FOLDERS", (str(self.tools / "lib"),)))
        before = self.look()
        self.assertEqual(self.dabt("add", "okular", "--yes")[0], 0)
        link = self.home / ".local/bin/okular"
        opened = lambda: subprocess.run([link, "a b.pdf"], capture_output=True, text=True, env={**os.environ, "LD_PRELOAD": ""})
        self.assertIn("opened a b.pdf with /", opened().stdout)
        self.assertIn("/libokular-arabic.so", opened().stdout)
        plugin.write_bytes(b"x libpoppler-qt6.so.3 libOkular6Core.so.6 x")
        self.assertEqual(opened().stdout, "opened a b.pdf with\n")
        self.assertIn("dabt update", opened().stderr)
        self.assertEqual(self.dabt("remove", "reader")[0], 0)
        self.assertEqual(self.look(), before)

    def test_an_okular_that_was_not_tried_is_left(self):
        self.program("okular", "#!/bin/sh\n")
        self.program("ldd", "#!/bin/sh\necho 'libc.so.6 => /lib/libc.so.6 (0x1)'\n")
        plugin = self.tools / "lib/qt6/plugins/okular_generators/okularGenerator_poppler.so"
        plugin.parent.mkdir(parents=True)
        plugin.write_bytes(b"x libpoppler-qt6.so.3 libOkular6Core.so.6 x")
        self.enter(mock.patch.object(reader, "FOLDERS", (str(self.tools / "lib"),)))
        before = self.look()
        self.assertEqual(self.dabt("add", "reader", "--yes")[0], 1)
        self.assertEqual(self.look(), before)

    def test_one_reader_that_does_not_suit_does_not_stop_the_other(self):
        self.papers("")
        self.zathura('#!/bin/sh\ncase $2 in */papers/*) echo not found ;; *) echo "libpoppler-glib.so.8 => $LD_LIBRARY_PATH/libpoppler-glib.so.8 (0x1)" ;; esac\n')
        code, text = self.dabt("add", "reader", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("لا توافق Papers", text)
        self.assertEqual([path.name for path in (self.home / ".local/bin").iterdir()], ["zathura"])

    def test_their_zathura_launcher_does_not_stop_papers(self):
        good = '#!/bin/sh\necho "libpoppler-glib.so.8 => $LD_LIBRARY_PATH/libpoppler-glib.so.8 (0x1)"\n'
        self.papers(good)
        self.zathura(good)
        mine = self.home / ".local/bin/zathura"
        mine.parent.mkdir(parents=True)
        mine.write_text("mine")
        self.assertEqual(self.dabt("add", "reader", "--yes")[0], 0)
        self.assertEqual(mine.read_text(), "mine")
        self.assertTrue((mine.parent / "papers").is_symlink())

    def test_a_library_that_does_not_suit_the_reader(self):
        self.zathura('#!/bin/sh\necho "libc.so.6: version GLIBC_2.38 not found"\n')
        before = self.look()
        code, text = self.dabt("add", "reader", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("لا توافق", text)
        self.assertEqual(self.look(), before)

    def test_their_own_reader_launcher_is_left(self):
        self.zathura("#!/bin/sh\n")
        path = self.home / ".local/bin/zathura"
        path.parent.mkdir(parents=True)
        path.write_text("mine")
        before = self.look()
        self.assertIn("موجود من قبل", self.dabt("add", "reader", "--yes")[1])
        self.assertEqual(self.look(), before)

    def test_firefox_keeps_other_languages(self):
        self.everything()
        with mock.patch.dict(os.environ, {"DICPATH": "/somewhere"}):
            code, text = self.dabt("add", "spelling", "--yes")
        self.assertIn("DICPATH", text)
        self.assertFalse((self.home / ".config/environment.d").exists())

    def test_pdf_text(self):
        self.assertIn("pdf", parts.choices())
        before = self.look()
        code, text = self.dabt("add", "نسخ", "--yes")
        self.assertEqual(code, 0)
        self.assertIn("file.pdf", text)
        self.assertTrue(os.access(self.home / ".local/bin/naskh", os.X_OK))
        self.assertEqual(self.dabt("remove", "pdf")[0], 0)
        self.assertEqual(self.look(), before)

    def test_pdf_text_that_cannot_start(self):
        before = self.look()
        self.files[pdf.FILE] = pdf_files(b"#!/bin/sh\nexit 1\n")
        with mock.patch.object(pdf, "CHECKSUM", hashlib.sha256(self.files[pdf.FILE]).hexdigest()):
            self.assertEqual(self.dabt("add", "pdf", "--yes")[0], 1)
        self.assertEqual(self.look(), before)

    def test_the_python_version_of_naskh_is_replaced(self):
        before = self.look()
        self.dabt("add", "pdf", "--yes")
        folder = self.home / ".local/share/dabt/naskh"
        shutil.rmtree(folder)
        (folder / "bin").mkdir(parents=True)
        (folder / "bin/naskh").write_bytes(says("old"))
        link = self.home / ".local/bin/naskh"
        link.unlink()
        link.symlink_to(folder / "bin/naskh")
        saved = added.load()
        saved["pdf"]["version"] = "0.1.0"
        for step in saved["pdf"]["steps"]:
            if step.get("path") == str(link):
                step["digest"] = f"link:{folder}/bin/naskh"
        added.save(saved)
        self.assertEqual(parts.old(), ["pdf"])
        self.assertEqual(self.dabt("update")[0], 0)
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["LICENSE", "NOTICES.txt", "naskh"])
        self.assertTrue(link.exists())
        self.dabt("remove", "pdf")
        self.assertEqual(self.look(), before)

    def test_the_page_shows_what_can_be_added(self):
        text = page.build([], cli.MARK, [("إملاء <x>", "dabt add spelling")])
        self.assertIn("dabt add spelling", text)
        self.assertIn("إملاء &lt;x&gt;", text)
        self.assertNotIn("يمكنك إضافته", page.build([], cli.MARK))

    def test_a_computer_that_does_not_fit_is_told(self):
        before = self.look()
        with mock.patch.object(pdf, "fits", lambda: False):
            self.assertNotIn("pdf", parts.choices())
            code, text = self.dabt("add", "pdf", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("لا يعمل على هذا الحاسوب", text)
        self.assertEqual(self.look(), before)

    def test_nothing_without_an_answer(self):
        before = self.look()
        self.assertEqual(self.dabt("add")[0], 2)
        self.assertEqual(self.dabt("add", "spelling")[0], 2)
        self.assertEqual(self.dabt("add", "nonsense", "--yes")[0], 2)
        self.assertEqual(self.dabt("remove")[0], 2)
        self.assertEqual(self.look(), before)

    def test_sentence_needs_office(self):
        self.assertNotIn("sentence", parts.choices())
        self.assertEqual(self.dabt("add", "sentence", "--yes")[0], 1)

    def test_remove_only_what_was_added(self):
        self.assertIn("لم أضفه أنا", self.dabt("remove", "pdf")[1])

    def test_the_font_comes_with_its_license_and_leaves(self):
        before = self.look()
        self.assertEqual(self.dabt("add", "font", "--yes")[0], 0)
        folder = self.home / ".local/share/fonts/dejavu-sans-mono"
        self.assertEqual({path.name for path in folder.iterdir()}, {"DejaVuSansMono.ttf", "DejaVuSansMono-Bold.ttf", "LICENSE"})
        self.assertEqual(self.dabt("remove", "font")[0], 0)
        self.assertEqual(self.look(), before)

    def test_word_fonts_answer_to_the_missing_names_and_leave(self):
        before = self.look()
        code, text = self.dabt("add", "قياس", "--yes")
        self.assertEqual(code, 0, text)
        folder = self.home / ".local/share/fonts/qiyas"
        self.assertEqual({path.name for path in folder.iterdir()}, {*(f"{name}-Regular.ttf" for name in (*word.STANDS_FOR, "QiyasArabic")), "OFL.txt"})
        for name, family in word.STANDS_FOR.items():
            data = (folder / f"{name}-Regular.ttf").read_bytes()
            self.assertIn(family.encode("utf-16-be"), data)
            self.assertIn(name.encode("utf-16-be"), data)
            self.assertEqual(word.checksum(data), word.MAGIC)
        self.assertEqual((folder / "QiyasArabic-Regular.ttf").read_bytes(), tiny_font("QiyasArabic"))
        self.assertTrue((self.home / ".config/fontconfig/conf.d" / word.RULES).exists())
        self.assertEqual(self.dabt("remove", "word")[0], 0)
        self.assertEqual(self.look(), before)

    def test_word_fonts_tell_about_a_rule_that_hides_them(self):
        rules = self.home / ".config/fontconfig/fonts.conf"
        rules.parent.mkdir(parents=True)
        rules.write_text("<fontconfig/>")
        self.program("fc-match", "#!/bin/sh\nprintf /usr/share/fonts/other.ttf\n")
        self.assertIn("~/.config/fontconfig/fonts.conf", self.dabt("add", "word", "--yes")[1])
        self.dabt("remove", "word")
        self.program("fc-match", f"#!/bin/sh\nprintf {self.home}/.local/share/fonts/qiyas/QiyasNaskh-Regular.ttf\n")
        self.assertNotIn("fonts.conf", self.dabt("add", "word", "--yes")[1])

    def test_word_fonts_are_offered_beside_an_office_only(self):
        self.assertNotIn("word", parts.choices())
        self.program("libreoffice")
        self.assertIn("word", parts.choices())

    def test_the_font_is_brought_by_fix_only(self):
        self.assertNotIn("font", parts.choices())

    def test_a_brought_font_that_does_not_work_leaves(self):
        before = self.look()
        for works in (False, True):
            with mock.patch.object(fonts, "fixer", lambda *_: lambda: works):
                self.assertEqual(fonts.bringer("monospace", "Some Font")(), works)
            self.assertEqual("font" in added.load(), works)
            if not works:
                self.assertEqual(self.look(), before)

    def test_fix_without_network_says_why(self):
        self.online = False
        before = self.look()
        broken = Result(BAD, "ا", "a", "ب", "b", fonts.bringer("monospace", "Some Font"))
        with mock.patch.object(cli.Session, "look", lambda _: [broken]):
            code, text = self.dabt("fix", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("تعذر التنزيل", text)
        self.assertEqual(self.look(), before)

    def test_editors_that_ask_for_a_country_get_ours(self):
        system = self.home / "system"
        system.mkdir()
        for name in ("ar_SA.dic", "ar_SA.aff", "arn.dic", "en_US.dic"):
            (system / name).write_text("theirs")
        before = self.look()
        links = self.home / ".config/enchant/hunspell"
        self.program("kate")
        with mock.patch.object(spelling, "SYSTEM", (str(system),)), mock.patch.dict(os.environ, {"LANG": "ar_EG.UTF-8"}):
            text = self.dabt("add", "spelling", "--yes")[1]
            self.assertIn("ar_SA.dic", text)
            self.assertIn("قاموس نظامك على إملاء", text)
            self.assertEqual({path.name for path in links.iterdir()}, {f"{name}.{kind}" for name in ("ar", "ar_SA", "ar_EG") for kind in ("aff", "dic")})
            self.assertEqual((links / "ar_EG.dic").read_text(), "1\nكتاب\n")
        self.dabt("remove", "spelling")
        self.assertEqual(self.look(), before)

    def test_looking_does_not_wake_an_office_that_was_never_opened(self):
        self.program("unopkg", OFFICE)
        before = self.look()
        self.dabt()
        self.assertEqual(self.look(), before)

    def test_editors_are_told_where_the_switch_is(self):
        self.assertNotIn("Ctrl+Shift+O", self.dabt("add", "spelling", "--yes")[1])
        self.dabt("remove", "spelling")
        self.program("kate")
        self.program("gnome-text-editor")
        text = self.dabt("add", "spelling", "--yes")[1]
        self.assertIn("Ctrl+Shift+O", text)
        self.assertNotIn("قاموس نظامك", text)
        self.assertIn("Languages", text)

    def test_office_reads_arabic_as_arabic_unless_it_knows_better(self):
        self.everything()
        for language, expected in (("en_US.UTF-8", True), ("C.UTF-8", True), ("", True), ("ar_EG.UTF-8", False), ("fa_IR", False), ("he", False)):
            with mock.patch.dict(os.environ, {"LANG": language}):
                self.dabt("add", "spelling", "--yes")
            self.assertEqual(office.ARABIC in (self.home / "office-list").read_text(), expected, language)
            self.dabt("remove", "spelling")
            self.assertEqual((self.home / "office-list").read_text(), "")

    def test_real_links_and_checksums_look_right(self):
        for name, part in parts.ALL.items():
            self.assertTrue(part.ARABIC and part.ENGLISH and part.SIZE, name)


if __name__ == "__main__":
    unittest.main()
