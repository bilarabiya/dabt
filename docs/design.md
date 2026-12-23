# ضبط (dabt)

Status: approved on 2026-12-23.

## Why

Most programs on Linux can show Arabic, but the settings around them are left to chance. One command should find what is wrong on a computer, say it in plain Arabic, and fix it.

ضبط means setting something right, and also adding the diacritics to a text.

## Measured on 2026-12-23

On one Arch computer with many Arabic fonts and the default font settings, Arabic text got `roya.ttf` in sans, FreeSerif in serif and FreeMono in fixed width. Better fonts were installed and not used.

Git shows `ملف.txt` as `"\331\205\331\204\331\201.txt"`. Setting `core.quotepath` to false fixes it.

A simple font rule fixed Arabic but changed the English font too. Naming the current English font first, then the Arabic one, with `binding="same"`, fixed fixed width text and left English alone. With Kawkab Mono for fixed width text on that computer, none of its 310 font families changed in English. On clean Arch and Debian the same rule put Noto Naskh Arabic in serif text.

A person's own font rules can override ours.

## Commands

1. `dabt` checks and changes nothing.
2. `dabt fix` shows each change and asks before it.
3. `dabt undo` puts everything back as it was.

## Checks in the first version

1. Fonts: which font really draws Arabic in sans, serif and fixed width text.
2. Git: Arabic file names.
3. Keyboard: is there an Arabic layout. Report only, because every desktop sets it differently.
4. Terminal: does it join and order Arabic. Report only.

## Rules

1. English must look exactly as before. After writing a font rule, compare the English fonts before and after, and take the rule back if any changed.
2. Never edit a file the person wrote. Our font rule has its own file in `~/.config/fontconfig/conf.d`. If their own rule wins, show where it is and leave it.
3. Never ask for the administrator password. If a font is missing, print the install command for their system.
4. Undo restores the earlier value, including "not set".
5. Nothing is sent anywhere.

## Arabic in a terminal that breaks Arabic

The people who need this most may see its output broken. The first line is a short Arabic word and a question in Arabic and English: does it look right? If not, the same report opens as a page in the browser. The answer is also the terminal check.

## Approaches

1. Python with nothing else to install. Chosen: easy to read before trusting it with settings, easy to test, and present on most Linux desktops.
2. Shell script. Runs everywhere, but reading fonts and undoing safely gets fragile.
3. Rust, like yusr. One file to download, but harder for people to read and add checks to.

## Adding a check

Each check is one small file that can look, fix and undo.

## Tests

Every check runs in an empty home folder. For each: broken is found, fix works, a second fix changes nothing, undo returns every file to its exact bytes. Then a run on clean Arch, Debian and Fedora containers.

## Not in the first version

Windows, macOS, a graphical window, the dwm bar, fzf.
