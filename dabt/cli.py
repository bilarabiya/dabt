import argparse
import os
import shlex
import shutil
import sys
import textwrap

from . import VERSION, added, checks, journal, myself, page, parts, screen
from .checks import fonts
from .download import Failed
from .result import BAD, GOOD, NOTE, Result
from .system import short

MARK = {GOOD: "✓", BAD: "✗", NOTE: "•"}
YES = {"y", "yes", "ن", "نعم"}
NO = {"n", "no", "ل", "لا"}

WORDS = {
    "title": ("العربية على حاسوبك", "Arabic on your computer"),
    "hint": ("للإصلاح شغل dabt fix وسيسألك قبل كل تغيير", "Run dabt fix to repair this. It asks before every change"),
    "fine": ("لا شيء يحتاج إلى إصلاح", "Nothing needs fixing"),
    "agree": ("هل توافق؟ y / n", "Do you agree? y / n"),
    "done": ("تم", "Done"),
    "skipped": ("تركته كما هو", "Left as it was"),
    "failed": ("لم ينجح الإصلاح، وأعدت كل شيء كما كان", "It did not work, and everything was put back"),
    "yours": ("إعداداتك الخاصة قد تكون السبب:", "Your own settings may be the reason:"),
    "restart": ("أغلق كل نوافذ الطرفية والبرامج المفتوحة ثم افتحها لترى الخط الجديد", "Close every terminal window and open program, then open them again to see the new font"),
    "back": ("للتراجع شغل dabt undo", "Run dabt undo to go back"),
    "nothing": ("لا تغييرات للتراجع عنها", "There are no changes to undo"),
    "restored": ("أعدت كما كان:", "Put back:"),
    "edited": ("غيرته بنفسك بعدي فتركته:", "You changed this after me, so I left it:"),
    "page": ("فتحت التقرير في المتصفح:", "The report is open in your browser:"),
    "saved": ("حفظت التقرير بالعربية هنا، افتحه في متصفح:", "The report in Arabic is saved here, open it in a browser:"),
    "more": ("يمكن إضافته بالأمر dabt add:", "You can add these with dabt add:"),
    "newer": ("يوجد إصدار أحدث، شغل dabt update:", "There are newer versions, run dabt update:"),
    "all": ("لا شيء آخر لإضافته هنا", "There is nothing else to add here"),
    "size": ("نحو {} ميغابايت", "about {} MB"),
    "system": ("في نظامك قاموس عربي من قبل، وسيبقى كما هو:", "Your system already has an Arabic dictionary, which stays as it is:"),
    "here": ("موجود من قبل، فلم أغير شيئا:", "Already here, so nothing was changed:"),
    "misfit": ("لا يعمل على هذا الحاسوب:", "Does not work on this computer:"),
    "working": ("أنزله الآن...", "Downloading..."),
    "removed": ("أزلته:", "Removed:"),
    "absent": ("لم أضفه أنا، فلا أزيله:", "I did not add this, so I do not remove it:"),
    "stuck": ("بقي هذا كما هو، فقد تغير بعدي أو تعذرت إزالته:", "This was left, because it changed after me or could not be removed:"),
    "unadded": ("لم تنجح الإضافة، وبقي كل شيء كما كان", "It was not added, and everything is as it was"),
    "lost": ("أزلت الإصدار القديم ولم ينجح الجديد. أعد المحاولة:", "The old version was removed and the new one did not work. Try again:"),
    "latest": ("ضبط وكل ما أضافه حديث", "dabt and everything it added are up to date"),
    "olddabt": ("يوجد إصدار أحدث من ضبط نفسه:", "There is a newer version of dabt itself:"),
    "bring": ("حدثه بهذا الأمر، ثم أعد dabt update:", "Update it with this command, then run dabt update again:"),
    "packaged": ("ضبط نفسه يحدثه مدير الحزم في نظامك", "Your system's package manager updates dabt itself"),
    "unsure": ("لم أعرف هل ضبط نفسه حديث", "Could not tell whether dabt itself is up to date"),
    "unknown": ("لا أعرف هذا الاسم. الأسماء:", "I do not know this name. The names are:"),
    "askadd": ("لا أستطيع أن أسألك هنا، فلم أغير شيئا. اكتب ما تريد مع ‎--yes", "I cannot ask you here, so nothing was changed. Name what you want and use --yes"),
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
                right = None if options.ask else screen.recall()
                if right is None:
                    print("\nمرحبا بالعالم\n")
                    print("هل الحروف متصلة ومرتبة؟")
                    right = ask("Is this joined and in order?  y / n")
                    print()
                    screen.remember(right)
                self.language = "ar" if right else "en"
                self.terminal = right
        if self.interactive and self.language == "ar":
            screen.right_to_left()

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
                Result(NOTE, "الطرفية لا تعرض العربية كما ينبغي. جرب طرفية جنوم أو Konsole أو st-arabic",
                       "The terminal does not show Arabic correctly. Try GNOME's terminal, Konsole or st-arabic")
            )
        return results

    def show(self, results):
        self.say("title")
        print()
        for result in results:
            print(wrap(f"{MARK[result.state]} {result.text(self.language)}"))
            if result.command:
                screen.command(result.command)
        print()


def look(session):
    results = session.look()
    session.show(results)
    broken = any(r.state == BAD for r in results)
    if broken:
        session.say("hint")
    elif all(r.state == GOOD for r in results):
        session.say("fine")
    more(session)
    if session.terminal is False:
        offers = [(parts.ALL[name].ARABIC, f"dabt add {name}") for name in parts.choices(session.terminal)]
        path, opened = page.show(results, MARK, offers)
        session.say("page" if opened else "saved", path)
        if "terminal" in parts.choices():
            print()
            add(session, ["terminal"], False)
    return 1 if broken else 0


def repair(session, result):
    try:
        return result.fix()
    except Failed as problem:
        print(wrap(problem.arabic if session.language == "ar" else problem.english))
        return False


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
        elif repair(session, result):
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


def title(session, name):
    part = parts.ALL[name]
    size = WORDS["size"][session.language == "en"].format(part.SIZE)
    return f"{part.ARABIC} ({size})" if session.language == "ar" else f"{part.ENGLISH} ({size})"


def more(session):
    for word, names in (("more", parts.choices(session.terminal)), ("newer", parts.old())):
        if names:
            print()
            session.say(word)
            for name in names:
                print(wrap(f"+ {title(session, name)}"))
                screen.command(f"dabt {'add' if word == 'more' else 'update'} {name}")


def known(session, names):
    names = list(dict.fromkeys(parts.NAMES.get(name, name) for name in names))
    if all(name in parts.ALL for name in names):
        return names
    session.say("unknown", " ".join(parts.ALL))
    return None


def attempt(session, action, name):
    session.say("working")
    try:
        return action(name)
    except Failed as problem:
        print(wrap(problem.arabic if session.language == "ar" else problem.english))
        session.say(*(("lost", f"dabt add {name}") if problem.lost else ("unadded",)))
        return None


def tell(session, notes):
    session.say("done")
    for note in notes:
        print(wrap("• " + note[session.language == "en"]))


def add(session, names, yes):
    names = known(session, names)
    if names is None:
        return 2
    chosen = bool(names)
    if not names:
        names = parts.choices(session.terminal)
        if not names:
            session.say("all")
            return 0
    if not yes and not session.interactive:
        session.say("askadd", " ".join(names))
        return 2
    changed = failed = False
    for name in names:
        part = parts.ALL[name]
        print(wrap(title(session, name)))
        if name in added.load() or part.present():
            session.say("here", name)
        elif not part.fits():
            session.say("misfit", name)
            failed = chosen
        else:
            if part.other():
                session.say("system", part.other())
            if not yes and not ask(WORDS["agree"][session.language == "en"]):
                session.say("skipped")
            else:
                notes = attempt(session, parts.add, name)
                if notes is None:
                    failed = True
                else:
                    tell(session, notes)
                    changed = True
        print()
    if changed:
        session.say("back")
    return 1 if failed else 0


def take(session, names):
    stuck = False
    for name in names:
        if name not in added.load():
            session.say("absent", name)
            continue
        kept = parts.remove(name)
        if kept:
            session.say("stuck", " ".join(short(item) for item in kept))
            stuck = True
        else:
            session.say("removed", name)
    return 1 if stuck else 0


def remove(session, names):
    names = known(session, names)
    if names is None:
        return 2
    if not names:
        session.say("unknown", " ".join(added.load() or parts.ALL))
        return 2
    return take(session, names)


def renew(session, yes):
    if myself.packaged():
        session.say("packaged")
        return True
    tried = os.environ.pop(myself.AGAIN, None)
    try:
        latest = myself.newer()
    except Failed as problem:
        print(wrap(problem.arabic if session.language == "ar" else problem.english))
        session.say("unsure")
        return False
    if latest is None:
        return True
    session.say("olddabt", f"    {VERSION} → {latest}")
    if not tried and myself.piped() and (yes or session.interactive and ask(WORDS["agree"][session.language == "en"])):
        session.say("working")
        if myself.upgrade():
            myself.restart(["update", "--" + session.language])
    session.say("bring", "    " + shlex.join(myself.command()))
    print()
    return False


def update(session, yes):
    current = renew(session, yes)
    names = parts.old()
    if not names:
        if current and not myself.packaged():
            session.say("latest")
        return 0 if current else 1
    failed = not current
    for name in names:
        print(wrap(title(session, name)))
        result = attempt(session, parts.update, name)
        if result is None:
            failed = True
        elif result[0]:
            session.say("stuck", " ".join(short(item) for item in result[0]))
            failed = True
        else:
            tell(session, result[1])
        print()
    return 1 if failed else 0


def undo(session):
    screen.forget()
    ours = list(added.load())
    stuck = take(session, reversed(ours))
    done, kept = journal.undo()
    if ours and not done and not kept:
        return stuck
    if not done and not kept:
        session.say("nothing")
    for path in dict.fromkeys(done):
        session.say("restored", short(path))
    for path in dict.fromkeys(kept):
        session.say("edited", short(path))
    return 1 if kept or stuck else 0


def main(arguments=None):
    parser = argparse.ArgumentParser(prog="dabt", description="ضبط: يفحص إعدادات العربية على لينكس ويصلحها")
    parser.add_argument("command", nargs="?", choices=("fix", "add", "remove", "update", "undo"), help="fix يصلح، و add يضيف، و remove يزيل، و update يحدث، و undo يعيد كل شيء كما كان")
    parser.add_argument("names", nargs="*", help="ما تضيفه أو تزيله: " + " ".join(parts.ALL))
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--yes", action="store_true", help="افعل دون سؤال")
    parser.add_argument("--ar", dest="language", action="store_const", const="ar", help="اكتب بالعربية دون سؤال عن الطرفية")
    parser.add_argument("--ask", action="store_true", help="اسأل عن الطرفية من جديد")
    parser.add_argument("--en", dest="language", action="store_const", const="en", help="write in English")
    options = parser.parse_args(arguments)
    if options.names and options.command not in ("add", "remove"):
        parser.error("names go with add or remove")
    try:
        session = Session(options)
        if options.command == "fix":
            return fix(session, options.yes)
        if options.command == "undo":
            return undo(session)
        if options.command == "add":
            return add(session, options.names, options.yes)
        if options.command == "remove":
            return remove(session, options.names)
        if options.command == "update":
            return update(session, options.yes)
        return look(session)
    except KeyboardInterrupt:
        print()
        return 130
