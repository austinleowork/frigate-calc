"""Copy the shared code into every page that uses it.
Sync and Bank come from garage.html and Board comes from blackjack.html.
Run with --check to only report pages that don't match."""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BANK = re.compile(r"const Bank = \(\(\) => \{.*?\n\}\)\(\);", re.S)
SYNC = re.compile(r"const Sync = \(\(\) => \{.*?\n\}\)\(\);", re.S)
BOARD = re.compile(r"<script>\nconst Board = \(\(\) => \{.*?</script>", re.S)


def stale(fix=False):
    out = []
    for name, find, source in (("Sync", SYNC, "garage.html"), ("Bank", BANK, "garage.html"), ("Board", BOARD, "blackjack.html")):
        good = find.search((ROOT / source).read_text(encoding="utf-8"))
        if not good:
            sys.exit(f"{source} has no {name} block")
        for page in sorted(ROOT.glob("*.html")):
            text = page.read_text(encoding="utf-8")
            found = find.search(text)
            if found and found[0] != good[0]:
                out.append(f"{page.name}: {name}")
                if fix:
                    page.write_text(text[:found.start()] + good[0] + text[found.end():], encoding="utf-8", newline="\n")
    return out


if __name__ == "__main__":
    check = "--check" in sys.argv
    pages = stale(fix=not check)
    print("\n".join(("needs sync  " if check else "updated  ") + p for p in pages) or "All pages already match.")
    sys.exit(1 if check and pages else 0)
