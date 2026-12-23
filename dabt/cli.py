import argparse
import shutil
import sys
import textwrap

from . import checks, journal, page
from .checks import fonts
from .result import BAD, GOOD, NOTE, Result
from .system import short

MARK = {GOOD: "✓", BAD: "✗", NOTE: "•"}
YES = {"y", "yes", "ن", "نعم"}
NO = {"n", "no", "ل", "لا"}

WORDS = {
    "title": ("العربية على حاسوبك", "Arabic on your computer"),
    "hint": ("للإصلاح شغل dabt fix وسيسألك قبل كل تغيير", "Run dabt fix to repair this. It asks before every change"),
    "fine": ("لا شيء يحتاج إلى إصلاح", "Nothing needs fixing"),
    "agree": ("هل توافق؟ (نعم أو لا)", "Do you agree? (yes or no)"),
    "done": ("تم", "Done"),
    "skipped": ("تركته كما هو", "Left as it was"),
    "failed": ("لم ينجح الإصلاح، وأعدت كل شيء كما كان", "It did not work, and everything was put back"),
    "yours": ("إعداداتك الخاصة قد تكون السبب:", "Your own settings may be the reason:"),
    "restart": ("أعد تشغيل البرامج المفتوحة لترى الخط الجديد", "Restart open programs to see the new font"),
    "back": ("للتراجع شغل dabt undo", "Run dabt undo to go back"),
    "nothing": ("لا تغييرات للتراجع عنها", "There are no changes to undo"),
    "restored": ("أعدت كما كان:", "Put back:"),
    "edited": ("غيرته بنفسك بعدي فتركته:", "You changed this after me, so I left it:"),
    "page": ("فتحت التقرير في المتصفح:", "The report is open in your browser:"),
    "ask": ("لا أستطيع أن أسألك هنا، فلم أغير شيئا. استعمل dabt fix --yes", "I cannot ask you here, so nothing was changed. Use dabt fix --yes"),
}


def ask(question):
    while True:
        try:
            answer = input(question + " ").strip().lower()
        except EOFError:
            return False
        if answer in YES:
            return True
        if answer in NO:
            return False


def wrap(text):
    if not sys.stdout.isatty():
        return text
    width = max(shutil.get_terminal_size().columns or 80, 20)
    return textwrap.fill(text, width, break_long_words=False, break_on_hyphens=False)


class Session:
    def __init__(self, options):
        self.interactive = sys.stdin.isatty() and sys.stdout.isatty()
        self.language = options.language
        self.terminal = None
        if self.language is None:
            self.language = "ar"
            if self.interactive:
                print("\nمرحبا بالعالم\n")
                right = ask("Is this joined and in order?  y / n")
                print()
                self.language = "ar" if right else "en"
                self.terminal = right

    def say(self, word, extra=""):
        text = WORDS[word][self.language == "en"]
        print(wrap(text))
        if extra:
            print(extra)

    def look(self):
        results = [result for check in checks.ALL for result in check.look()]
        if self.terminal is True:
            results.append(Result(GOOD, "الطرفية تعرض العربية متصلة ومرتبة", "The terminal joins and orders Arabic"))
        elif self.terminal is False:
            results.append(
                Result(NOTE, "الطرفية لا تعرض العربية كما ينبغي. جرب GNOME Terminal أو Konsole أو st-arabic",
                       "The terminal does not show Arabic correctly. Try GNOME Terminal, Konsole or st-arabic")
            )
        return results

    def show(self, results):
        self.say("title")
        print()
        for result in results:
            print(wrap(f"{MARK[result.state]} {result.text(self.language)}"))
            if result.command:
                print("    " + result.command)
        print()


def look(session):
    results = session.look()
    session.show(results)
    broken = any(r.state == BAD for r in results)
    if broken:
        session.say("hint")
    elif all(r.state == GOOD for r in results):
        session.say("fine")
    if session.terminal is False:
        session.say("page", page.show(results, MARK))
    return 1 if broken else 0


def fix(session, yes):
    results = [r for r in session.look() if r.state == BAD]
    if not results:
        session.say("fine")
        return 0
    if not yes and not session.interactive:
        session.say("ask")
        return 2
    changed = failed = False
    font_before = fonts.current_choices()
    for result in results:
        print(wrap(result.offer(session.language)))
        if not yes and not ask(WORDS["agree"][session.language == "en"]):
            session.say("skipped")
        elif result.fix():
            session.say("done")
            changed = True
        else:
            session.say("failed")
            failed = True
        print()
    if failed and fonts.why():
        session.say("yours", " ".join(fonts.why()))
    if fonts.current_choices() != font_before:
        session.say("restart")
    if changed:
        session.say("back")
    return 1 if failed else 0


def undo(session):
    done, kept = journal.undo()
    if not done and not kept:
        session.say("nothing")
    for path in dict.fromkeys(done):
        session.say("restored", short(path))
    for path in dict.fromkeys(kept):
        session.say("edited", short(path))
    return 1 if kept else 0


def main(arguments=None):
    parser = argparse.ArgumentParser(prog="dabt", description="ضبط: يفحص إعدادات العربية على لينكس ويصلحها")
    parser.add_argument("command", nargs="?", choices=("fix", "undo"), help="fix يصلح بعد سؤالك، و undo يعيد كل شيء كما كان")
    parser.add_argument("--yes", action="store_true", help="أصلح دون سؤال")
    parser.add_argument("--ar", dest="language", action="store_const", const="ar", help="اكتب بالعربية دون سؤال عن الطرفية")
    parser.add_argument("--en", dest="language", action="store_const", const="en", help="write in English")
    options = parser.parse_args(arguments)
    try:
        session = Session(options)
        if options.command == "fix":
            return fix(session, options.yes)
        if options.command == "undo":
            return undo(session)
        return look(session)
    except KeyboardInterrupt:
        print()
        return 130
