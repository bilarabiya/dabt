from xml.sax.saxutils import escape

from ..journal import change
from ..result import BAD, GOOD, NOTE, Result
from ..system import config_home, families, has, run, short

LETTERS = [*range(0x621, 0x63B), *range(0x641, 0x64B)]
STYLES = ("", ":bold", ":italic")
WATCHED = (
    "sans-serif", "serif", "monospace", "system-ui", "sans", "mono", "Arial", "Helvetica",
    "Times New Roman", "Courier New", "Verdana", "Georgia", "Consolas", "No Such Font",
)
KINDS = {
    "sans-serif": (
        "الخط العادي", "Normal text",
        ("Noto Sans Arabic", "Noto Sans Arabic UI", "IBM Plex Sans Arabic", "Vazirmatn", "Cairo", "Tajawal", "Almarai", "Noto Kufi Arabic", "DejaVu Sans"),
    ),
    "serif": (
        "خط القراءة", "Reading text",
        ("Noto Naskh Arabic", "Amiri", "Scheherazade New", "Noto Naskh Arabic UI", "Lateef", "Markazi Text"),
    ),
    "monospace": (
        "الخط الثابت", "Fixed width text",
        ("DejaVu Sans Mono", "Kawkab Mono", "Vazir Code"),
    ),
}
UNEVEN = "Kawkab Mono"
TERMINALS = ("ptyxis", "gnome-terminal", "kgx", "xfce4-terminal", "mate-terminal", "lxterminal", "tilix", "terminator", "guake", "sakura")
INSTALL = {
    "arch": ("sudo pacman -S noto-fonts", "sudo pacman -S noto-fonts", "sudo pacman -S ttf-dejavu"),
    "debian": ("sudo apt install fonts-noto-core", "sudo apt install fonts-noto-core", "sudo apt install fonts-dejavu"),
    "fedora": (
        "sudo dnf install google-noto-sans-arabic-fonts",
        "sudo dnf install google-noto-naskh-arabic-fonts",
        "sudo dnf install dejavu-sans-mono-fonts",
    ),
}


def rule_file():
    return config_home() / "fontconfig" / "conf.d" / "60-dabt.conf"


def covers(charset, letters=LETTERS):
    spans = []
    for part in charset.split():
        first, _, last = part.partition("-")
        spans.append((int(first, 16), int(last or first, 16)))
    return all(any(a <= letter <= b for a, b in spans) for letter in letters)


def arabic_font(kind):
    text = run("fc-match", "-s", "-f", "%{family[0]}\t%{charset}\n", kind) or ""
    for line in text.splitlines():
        family, _, charset = line.partition("\t")
        if covers(charset):
            return family
    return None


def arabic_fonts(kind):
    return [arabic_font(kind), arabic_font(kind + ":lang=ar")]


def good(kind):
    names = KINDS[kind][2]
    if kind == "monospace" and any(has(name) for name in TERMINALS):
        return tuple(name for name in names if name != UNEVEN)
    return names


def suits(kind, family, english):
    if not family:
        return False
    if family in good(kind) or family == english:
        return True
    return kind != "monospace" and chosen_by_person(family)


NEUTRAL = ("env", "FC_LANG=en")


def english_font(kind):
    return run(*NEUTRAL, "fc-match", "-f", "%{family[0]}", kind + ":lang=en")


def english_view():
    return [run(*NEUTRAL, "fc-match", "-f", "%{file} %{index} %{style[0]}", name + ":lang=en" + style) for name in WATCHED for style in STYLES]


def installed():
    return set((run("fc-list", "-f", "%{family[0]}\n", ":charset=639") or "").splitlines())


def own_files():
    base = config_home() / "fontconfig"
    paths = [base / "fonts.conf", *sorted(base.glob("conf.d/*.conf"))]
    return [p for p in paths if p != rule_file() and p.is_file()]


def chosen_by_person(family):
    return any(f">{escape(family)}<" in p.read_text(encoding="utf-8", errors="replace") for p in own_files())


def rule(choices):
    parts = []
    for kind, (english, arabic) in choices.items():
        names = "".join(f"<string>{escape(name)}</string>" for name in (english, arabic))
        parts.append(
            '  <match target="pattern">\n'
            f'    <test qual="any" name="family"><string>{kind}</string></test>\n'
            f'    <edit name="family" mode="prepend" binding="same">{names}</edit>\n'
            "  </match>\n"
        )
    return (
        '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">\n<fontconfig>\n'
        + "".join(parts)
        + "</fontconfig>\n"
    )


def current_choices():
    from xml.etree import ElementTree

    try:
        tree = ElementTree.parse(rule_file())
    except (OSError, ElementTree.ParseError):
        return {}
    found = {}
    for match in tree.getroot().findall("match"):
        names = [s.text for s in match.findall("edit/string")]
        if len(names) == 2:
            found[match.findtext("test/string")] = tuple(names)
    return found


def fixer(kind, english, wanted):
    def fix():
        before = english_view()
        choices = {**current_choices(), kind: (english, wanted)}

        def act():
            rule_file().write_text(rule(choices), encoding="utf-8")
            return english_view() == before and arabic_fonts(kind) == [wanted, wanted]

        return change(rule_file(), act)

    return fix


def bringer(kind, english):
    def fix():
        from .. import added, parts

        if "font" in added.load():
            return False
        parts.add("font")
        if fixer(kind, english, parts.font.FAMILY)():
            return True
        parts.remove("font")
        return False

    return fix


def command(kind):
    for name in families():
        name = "debian" if name == "ubuntu" else name
        if name in INSTALL:
            return INSTALL[name][list(KINDS).index(kind)]
    return ""


def look():
    if not has("fc-match"):
        return []
    have = installed()
    results = []
    for kind, (arabic_title, english_title, _) in KINDS.items():
        names = good(kind)
        plain, asked = arabic_fonts(kind)
        english = english_font(kind)
        now = asked if suits(kind, plain, english) else plain
        if suits(kind, now, english):
            results.append(Result(GOOD, f"{arabic_title}: العربية بخط {now}", f"{english_title}: Arabic uses {now}"))
            continue
        wanted = next((name for name in names if name in have), None)
        shown = now or "?"
        if wanted is None and kind == "monospace":
            results.append(
                Result(
                    BAD,
                    f"{arabic_title}: العربية بخط {shown}، ولا يناسب الطرفية",
                    f"{english_title}: Arabic uses {shown}, which does not suit terminals",
                    f"{arabic_title}: إنزال DejaVu Sans Mono واستعماله للعربية (نحو 6 ميغابايت)",
                    f"{english_title}: download DejaVu Sans Mono and use it for Arabic (about 6 MB)",
                    bringer(kind, english),
                )
            )
            continue
        if wanted is None:
            line = command(kind)
            results.append(
                Result(
                    NOTE,
                    f"{arabic_title}: ليس عندك خط عربي مناسب. ثبت {names[0]}" + (" أو شغل:" if line else ""),
                    f"{english_title}: no suitable Arabic font. Install {names[0]}" + (" or run:" if line else ""),
                    command=line,
                )
            )
            continue
        results.append(
            Result(
                BAD,
                f"{arabic_title}: العربية بخط {shown}، وعندك {wanted}",
                f"{english_title}: Arabic uses {shown}, and you have {wanted}",
                f"{arabic_title}: استعمال {wanted} للعربية",
                f"{english_title}: use {wanted} for Arabic",
                fixer(kind, english, wanted),
            )
        )
    return results


def why():
    return [short(p) for p in own_files()]
