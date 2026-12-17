"""Turn the Bylaws draft (Markdown) into content/pages/text.html, the full-draft page: one section per article, each § heading with chips for its marks, internal notes stripped.

usage: python -I tools/draft_to_page.py [path-to-BYLAWS-DRAFT.md]
Default source: ../docs/structure-brainstorm/BYLAWS-DRAFT.md (the Libertarian Party Presentation project).
Fails, writing nothing, if a person's name, a working-note label (Q7, F3, D18 ...) or a long dash survives.
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SRC = ROOT.parent / "docs" / "structure-brainstorm" / "BYLAWS-DRAFT.md"
OUT = ROOT / "content" / "pages" / "text.html"

# One line per section for the previews and the "On This Page" list.
SUMMARIES = {
    "preamble": "Why the party limits its own power: divided, written down and answerable.",
    "art-1": "The name, purposes and membership pledge; sustaining membership; dues approved by the states.",
    "art-2": "The four bodies, no double seats, listed powers, ranked documents, open proceedings and how votes count.",
    "art-3": "One floor, two tallies: the Members Chamber, the States Chamber, what each vote needs and the presiding officer.",
    "art-4": "The Chair-Elect ladder, the cabinet of six, its listed powers and limits, emergencies, removal and vacancies.",
    "art-5": "One Councillor per affiliate, voting on the record: the veto, the hold, approvals and official messaging.",
    "art-6": "Seven members, four credentialed: who may bring a case, what it decides and how it rules.",
    "art-7": "Charters, autonomy, the guaranteed floor, revocation for cause, replacement, no regions and compacts.",
    "art-8": "Due process, protected records, no rule after the fact, speaking for oneself and the People's Champion.",
    "art-9": "The budget, an elected Treasurer outside the cabinet, the Audit Committee, conflicts and today's cash rules.",
    "art-10": "Nominating the ticket in both chambers, filling vacancies, support and suspension with appeal.",
    "art-11": "Remote meetings and recorded votes, preferential voting and Robert's Rules.",
    "art-12": "Two-thirds plus a States majority to amend; structural changes ratified; the eight-year review.",
    "art-13": "The National Committee promulgates the adopted Bylaws.",
    "transition": "The sheet attached to the motion to adopt: the steps for 2028, not part of the Bylaws.",
    "changes": "Today's provisions with no home in the draft, and the convention rules it would force to change.",
}

ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10,
         "XI": 11, "XII": 12, "XIII": 13}


def fail(msg):
    sys.exit(f"draft_to_page: {msg}")


def label_case(text):
    """Headings follow the site's label rule: & for "and"."""
    return re.sub(r"\bAnd\b", "&", text)


def dashes(text):
    """The site allows no long dashes: a range becomes "to"."""
    text = re.sub(r"(\S)–(\S)", r"\1 to \2", text)
    return text.replace("—", ", ")


def chips(inner):
    """The marks on a section, e.g. "Changed Art. 7.1; Decided Q19", as a row of chips."""
    out = []
    inner = dashes(inner)
    for seg in inner.split(";"):
        m = re.match(r"\s*(Carried|Changed)\s+((?:Art\.|Rule)\s*[^,;]*(?:,\s*[\d.()a-z]+)*)", seg)
        if m:
            verb = "Carries" if m.group(1) == "Carried" else "Changes"
            kind = "carried" if m.group(1) == "Carried" else "changed"
            out.append((kind, f"{verb} {m.group(2).strip()}"))
    has_dec = re.search(r"\b(Decided|Adopted)\b", inner)
    has_draft = re.search(r"\bDraft\b", inner) and "rough draft" not in inner
    if has_dec:
        out.append(("decided", "Decided"))
    if has_draft:
        out.append(("draft", "Draft Wording"))
    if not out:
        return ""
    return '<span class="dmarks">' + "".join(
        f'<span class="dmark dmark--{k}">{html.escape(t)}</span>' for k, t in out) + "</span>"


def inline(text, link_refs=True):
    """Escape, strip working notes, and apply the little Markdown the draft uses."""
    text = dashes(text)
    # working-note labels inside parentheses and brackets
    text = re.sub(r";\s*Decided [A-Z]\d+(?:,\s*\d{4}-\d\d-\d\d)?", "", text)
    text = re.sub(r"\s*\((?:Q\d+[A-Z]?)\)", "", text)
    text = re.sub(r"(?<!\*\*)\s*\[Decided[^\]]*\](?!\*\*)", "", text)
    text = html.escape(text, quote=False)
    # bold marks on list items: **[Changed Art. 6.4]**
    text = re.sub(r"\*\*\[([^\]]*)\]\*\*", lambda m: chips(m.group(1)), text)
    # other bracketed notes stay, set apart
    text = re.sub(r"\[(Draft)[;,:]?\s*([^\]]*)\]", lambda m: f'<span class="dnote">Draft: {m.group(2)}</span>', text)
    text = re.sub(r"\[([^\]]+)\]", r'<span class="dnote">\1</span>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    if link_refs:
        text = re.sub(r"§(\d+)\.(\d+)", r'<a class="sref" href="#s\1-\2">§\1.\2</a>', text)
    return text


def section_head(block):
    m = re.match(r"\*\*(§(\d+)\.(\d+))\s*(.*?)\s*(?:\[([^\]]*)\])?\*\*\s*(.*)$", block, re.S)
    if not m:
        return None
    ref, a, b, title, dmarks, rest = m.groups()
    title = label_case(dashes(title.rstrip(".")))
    head = (f'<h3 class="dsec__h" id="s{a}-{b}"><span class="dsec__n">{ref}</span>'
            f'{" " + html.escape(title, quote=False) if title else ""}</h3>')
    head += chips(dmarks or "")
    return head + (f"<p>{inline(rest)}</p>" if rest.strip() else "")


def list_block(lines, ordered):
    items, cur = [], None
    pat = r"^\d+\.\s+" if ordered else r"^-\s+"
    for ln in lines:
        if re.match(pat, ln):
            if cur is not None:
                items.append(cur)
            cur = re.sub(pat, "", ln)
        else:
            cur = (cur or "") + " " + ln.strip()
    if cur is not None:
        items.append(cur)
    tag = "ol" if ordered else "ul"
    return f'<{tag} class="dlist">' + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{tag}>"


def table_block(lines):
    rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in lines if not re.match(r"^\|[-| ]+\|$", ln.strip())]
    head, body = rows[0], rows[1:]
    out = ['<div class="dtable" tabindex="0" role="region" aria-label="What Each Vote Requires"><table><thead><tr>']
    out += [f'<th scope="col">{inline(c, False)}</th>' for c in head]
    out.append("</tr></thead><tbody>")
    for r in body:
        out.append("<tr>" + f'<th scope="row">{inline(r[0])}</th>' + "".join(f"<td>{inline(c)}</td>" for c in r[1:]) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def render_block(block):
    lines = block.splitlines()
    first = lines[0]
    if first.startswith("|"):
        return table_block(lines)
    if first.startswith(">"):
        text = " ".join(re.sub(r"^>\s?", "", ln) for ln in lines)
        return f'<aside class="dnote-box">{inline(text)}</aside>'
    if re.match(r"^\d+\.\s", first):
        return list_block(lines, True)
    if first.startswith("- "):
        return list_block(lines, False)
    if re.match(r"^\([a-z]\)\s", first):
        return '<ul class="dlist dlist--alpha">' + "".join(f"<li>{inline(ln)}</li>" for ln in lines) + "</ul>"
    joined = " ".join(ln.strip() for ln in lines)
    head = section_head(joined)
    if head:
        return head
    return f"<p>{inline(joined)}</p>"


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SRC
    md = src.read_text(encoding="utf-8")
    # the body starts at the preamble; the internal flag list is left out
    md = md[md.index("## Preamble"):]
    md = re.sub(r"# Flags For Ethan.*?(?=## Today's Provisions)", "", md, flags=re.S)

    sections, cur = [], None
    for block in re.split(r"\n\s*\n", md):
        block = block.strip("\n")
        if not block.strip() or block.strip() == "---":
            continue
        if block.startswith("## ") or block.startswith("# "):
            title = block.lstrip("#").strip()
            m = re.match(r"Article ([IVX]+): (.*)", title)
            if m:
                n = ROMAN[m.group(1)]
                sid, toc, h = f"art-{n}", f"{m.group(1)}. {label_case(m.group(2))}", f"Article {m.group(1)}: {label_case(m.group(2))}"
            elif title == "Preamble":
                sid, toc, h = "preamble", "Preamble", "Preamble"
            elif title.startswith("Attached"):
                sid, toc, h = "transition", "Transition Sheet", "Attached To The Motion To Adopt: Transition"
            elif title.startswith("Today's Provisions"):
                sid, toc, h = "changes", "What Else Changes", "What Else Changes"
                cur = {"id": sid, "toc": toc, "h": h, "body": ['<h3 class="dsec__h">Today\'s Provisions With No Home Here</h3>']}
                sections.append(cur)
                continue
            elif title.startswith("Convention Rules This Draft"):
                cur["body"].append('<h3 class="dsec__h">Convention Rules This Draft Would Change</h3>')
                continue
            else:
                fail(f"unexpected heading: {title}")
            cur = {"id": sid, "toc": toc, "h": h, "body": []}
            sections.append(cur)
            continue
        if cur is None:
            fail("text before the first heading")
        cur["body"].append(render_block(block))

    parts = [
        '<header class="page-head page-head--paper has-ph">',
        '  {{include photo name="quill" mode="ph--wash" vars="--ph-o:0.28;--ph-mask:linear-gradient(0deg,transparent,#000 40%)" sizes="100vw" load="lazy"}}',
        '  <div class="container">',
        '    {{crumbs}}',
        '    <h1 class="page-title" data-split>Constitutional Draft 0.2</h1>',
        '    <p class="paper-name" data-reveal data-reveal-delay="250">Bylaws of the Libertarian Party, rewritten on a separated-powers model. Nothing here is adopted.</p>',
        '    <div class="paper-meta" data-reveal data-reveal-delay="350">',
        '      <p class="paper-meta__note">{{icon_info}}<span>"Art." means an article of today\'s Bylaws; "§" means a section of this draft. The chips under each section say how it stands.</span></p>',
        '      <a class="btn btn--ghost btn--sm" data-ext="bylaws-2026">Today\'s Bylaws (PDF){{icon_arrow_up_right}}</a>',
        '    </div>',
        '    <ul class="dmarks dmarks--key" aria-label="What The Marks Mean">',
        '      <li class="dmark dmark--carried">Carries Art.</li><li class="dmark-key__t">Today\'s provision, kept in substance.</li>',
        '      <li class="dmark dmark--changed">Changes Art.</li><li class="dmark-key__t">Today\'s provision, with the acting body or the rule changed.</li>',
        '      <li class="dmark dmark--decided">Decided</li><li class="dmark-key__t">A settled decision of the drafting process.</li>',
        '      <li class="dmark dmark--draft">Draft Wording</li><li class="dmark-key__t">Wording filled in so the document reads whole; not yet agreed.</li>',
        '    </ul>',
        '  </div>',
        '</header>',
        '',
        '<div class="container paper paper--draft">',
        '  <aside class="paper__toc">{{toc}}</aside>',
        '  <div class="paper__body">',
    ]
    for s in sections:
        summary = SUMMARIES[s["id"]]
        parts.append(f'    <section class="paper__sec dsec" id="{s["id"]}" data-section '
                     f'data-title="{html.escape(s["toc"])}" data-summary="{html.escape(summary)}">')
        parts.append(f'      <h2 class="paper__h">{html.escape(s["h"], quote=False)}</h2>')
        parts.append('      <div class="dsec__body">')
        parts += ["        " + b for b in s["body"]]
        parts.append("      </div>")
        parts.append("      {{backlinks}}")
        parts.append("    </section>")
    parts += ["  </div>", "</div>", ""]
    out = "\n".join(parts)

    # nothing private or internal may reach the page
    text_only = re.sub(r"<[^>]+>", " ", out)
    for word in ("Ethan", "Claude", "NOTES.md", "quotes.json"):
        if word in out:
            fail(f"'{word}' would reach the page")
    left = sorted(set(re.findall(r"\b[QFDOR]\d{1,2}\b", text_only)))
    if left:
        fail(f"working-note labels would reach the page: {left}")
    if re.search(r"[–—]", out):
        fail("a long dash would reach the page")
    OUT.write_text(out, encoding="utf-8", newline="\n")
    print(f"wrote {OUT} ({len(sections)} sections, {out.count('class=\"dsec__h\"')} section headings)")


if __name__ == "__main__":
    main()
