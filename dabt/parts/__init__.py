from .. import added
from ..download import Failed
from . import font, fuzzy, menu, office, pdf, reader, scan, search, sentence, spelling, terminal, word

ALL = {"spelling": spelling, "sentence": sentence, "word": word, "pdf": pdf, "scan": scan, "reader": reader, "search": search, "terminal": terminal, "menu": menu, "fzf": fuzzy, "font": font}
NAMES = {"إملاء": "spelling", "سياق": "sentence", "قياس": "word", "qiyas": "word", "نسخ": "pdf", "كشف": "scan", "kashf": "scan", "قارئ": "reader", "zathura": "reader", "papers": "reader", "okular": "reader", "طرفية": "terminal", "يسر": "search", "يُسر": "search", "قائمة": "menu", "قطف": "fzf", "qatf": "fzf", "خط": "font"}


def useful(part):
    return not hasattr(part, "useful") or part.useful()


def choices(shows=None):
    ours = added.load()
    names = [name for name, part in ALL.items() if name not in ours and part.fits() and not part.present() and useful(part)]
    if shows is None or "terminal" not in names:
        return names
    names.remove("terminal")
    return names if shows else ["terminal", *names]


def old():
    return [name for name, entry in added.load().items() if name in ALL and entry["version"] != ALL[name].VERSION]


def add(name, files=None):
    files = ALL[name].gather() if files is None else files
    record = added.Record(name, ALL[name].VERSION)
    try:
        return ALL[name].add(record, files)
    except BaseException:
        added.remove(name, office.remove)
        raise


def remove(name):
    return added.remove(name, office.remove)


def update(name):
    files = ALL[name].gather()
    kept = remove(name)
    if kept:
        return kept, []
    try:
        return kept, add(name, files)
    except Failed as problem:
        problem.lost = True
        raise
