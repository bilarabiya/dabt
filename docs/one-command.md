# One command for Arabic on a computer

Status: approved on 2026-12-24.

## Why

Arabic breaks in many places, and each of our projects repairs one of them. Today a person has to find nine projects, read nine pages and install each in a different way: `pipx`, a file opened in LibreOffice, a file copied with the administrator password, or code built with `make`. Few people will.

dabt already checks a computer, asks before every change and puts everything back. It should also bring the repairs.

## What a person sees

`dabt` checks, as today, and now also says what is missing:

    ✓ أسماء الملفات العربية ظاهرة في git
    ✗ لايبر أوفيس لا يدقق الإملاء العربي
    • لا يوجد ما يستخرج النص السليم من ملفات PDF

`dabt add` lists what can be added on this computer, each in one line with its size, and asks which.

1. `dabt add` asks, `dabt add spelling pdf` adds these two.
2. `dabt remove spelling` takes one away.
3. `dabt update` brings newer versions of what was added.
4. `dabt fix` and `dabt undo` stay exactly as they are. `undo` also removes what was added.

## The parts

First version, because these need no building and no administrator password:

1. `spelling`: the إملاء dictionary, for LibreOffice, Firefox, Vim and Neovim, and programs that read a dictionary from the home folder.
2. `sentence`: سياق, for LibreOffice.
3. `pdf`: نسخ. Its first version was in Python and kept its libraries in its own folder. Since 0.2.0 it is one ready made program.

Second version:

4. `search`: يسر, for the terminal and Neovim. It needs ready made programs in its releases first, so nobody has to install Rust.

Third version, only for people who use these programs:

5. `terminal`: st-arabic, and `menu`: dmenu-arabic. People change these in their own code, so dabt never replaces a copy it did not install. It puts ours beside it.

Since 0.6.0 also `reader`: poppler-arabic, only for people who use zathura. It was left out at first, because it fitted one exact version of poppler. Its library now carries poppler inside, so system updates do not stop it.

Since 0.6.9 also `word`: the قياس fonts, for people who have LibreOffice, ONLYOFFICE, AbiWord or Calligra. It says so when a rule in the person's own font settings hides them, and leaves that rule alone.

`dabt update` first looks whether dabt itself is old, because the versions of the parts are written in it. With pipx it asks, renews itself and starts again. Otherwise it shows the command.

Not offered: browser extensions, because browsers only install them from their own window. dabt shows the link.

## Rules

The rules of dabt stay, and four are added:

1. It downloads only when asked, only from the releases of بالعربية, and only the version written in dabt itself. Each file is compared with a checksum also written in dabt, and refused if it differs. The page that says dabt sends nothing must say this too.
2. Nothing asks for the administrator password. If a part cannot work without it, dabt prints the command and explains it.
3. It never replaces something the person already has. If another Arabic dictionary is installed, it says so and asks.
4. It says what it cannot repair. Programs that draw Arabic themselves need their own repair, and dabt names the ones it recognizes instead of saying that all is well.

There is no background service. After a system update, running `dabt` again shows whether something broke.

## Ways considered

1. Grow dabt. Chosen: the checks, the questions and the undo are built and tested, and it changes only the home folder.
2. Packages for each system (AUR, apt, dnf). Best for people who know them, and updates come by themselves. But each system needs its own packages kept fresh, and a package cannot change a person's own settings. Useful later beside dabt.
3. Our own Linux system with everything inside. The most complete, but people would have to leave the system they know, and it is a large thing to keep safe and up to date.

## Measured on 2026-12-24

1. The `hunspell` command and KDE programs read `~/.local/share/hunspell`. GNOME programs read `~/.config/enchant/hunspell`. Neither needs the administrator password.
2. Firefox can be pointed to a folder by its setting `spellchecker.dictionary_path`, but then the system dictionaries of other languages disappear. The variable `DICPATH` adds a folder and keeps them, so dabt uses it. It is seen after the next login.
3. LibreOffice accepts adding and removing an extension by command, also while it is open.

4. A clean Debian leaves out `python3-uno`, which سياق needs. dabt prints the command for it.
5. The `hunspell` command of Debian does not look in the home folder. Programs from KDE do it themselves.

Not tested yet: Kate on Debian and Fedora, and programs from Flatpak or Snap, which dabt does not touch.

## Tests

For every part, in an empty home folder: add works, adding again changes nothing, remove leaves every file as it was, a damaged download is refused, and no network stops it cleanly with a plain message. Then the whole path on clean Arch, Debian and Fedora.

## Done when

A person with a new Debian, Fedora or Arch desktop installs dabt, runs `dabt fix` and `dabt add`, and has: a good Arabic font, readable file names, Arabic spelling in LibreOffice, and correct text from a PDF, without the administrator password unless a font or a program is missing.
