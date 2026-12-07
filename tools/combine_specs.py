# Combine all 13 artifacts into one spec-only HTML. Source files are never modified.
# Drops: header table, required-sections table, "Answers: Q.." lines, acceptance checks,
# Reviewed-by table and Appendix. Usage: python3 tools/combine_specs.py [out.html]
import re, glob, os, sys, html

repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files = sorted(glob.glob(f"{repo}/specs/layer-*/artifact-*.html"))
QL = r"(?:Q\d+\.\d+|\bto\b|\band\b|[,;\s]|the values come from)*"

CELL = re.compile(r"<t[hd][^>]*>.*?</t[hd]>", re.S)
def drop_q_columns(s):
    def fix(m):
        t = m.group(0)
        rows = re.findall(r"<tr[^>]*>.*?</tr>", t, re.S)
        W = max(len(CELL.findall(r)) for r in rows)
        full = [r for r in rows if len(CELL.findall(r)) == W]      # skip colspan group rows
        rows = full
        hdr = [re.sub(r"<[^>]+>", "", c).strip() for c in CELL.findall(rows[0])]
        body = [[re.sub(r"<[^>]+>|&mdash;|&nbsp;", "", c).strip() for c in CELL.findall(r)] for r in rows[1:]]
        idx = {j for j, h in enumerate(hdr) if re.fullmatch(r"Q|Questions?|Answers", h)
               or (body and all(re.fullmatch(r"(?:" + QLIST + r")?", b[j]) for b in body) and any(b[j] for b in body))}
        if not idx: return t
        def row(r):
            k = iter(range(99))
            return CELL.sub(lambda c: "" if next(k) in idx else c[0], r)
        return re.sub(r"<tr[^>]*>.*?</tr>", lambda r: row(r[0]) if len(CELL.findall(r[0])) == W else r[0], t, flags=re.S)
    return re.sub(r"<table.*?</table>", fix, s, flags=re.S)

QLIST = r"Q\d+\.\d+(?:\s*(?:,|;|to|and)\s*Q\d+\.\d+)*"
INLINE = [
    (r"<text[^>]*>\s*" + QLIST + r"\s*</text>", ""),                     # SVG label that is only Q refs
    (r"[ \t]*\((?:decision\s*)?" + QLIST + r"\)", ""),    # (Q4.2) / (decision Q2.20)
    (r"\(" + QLIST + r"\s*[,;]\s*", "("),                                  # (Q6.8, revised ...)
    (r"\s*[,;]\s*" + QLIST + r"(?=\))", ""),                              # (M11, Q5.7)
    (r"rationale:\s*" + QLIST + r"\s*;?\s*", ""),                          # rationale: Q2.14; text
    (r"(</span>)\s+" + QLIST + r"(?=\s*</td>)", r"\1"),                    # Decision</span> Q6.1, Q6.2
    (r"(class=\"lbl\">)" + QLIST + r"\s*;\s*", r"\1"),                     # SVG: Q6.9; L7
    (r"\bthe " + QLIST + r" experiments", "the experiments"),
    (r"\b" + QLIST + r" experiments", "experiments"),
    (r"\s*Rationale per item: conversation log, " + QLIST + r"\.", ""),
    (r"(</span>)\s+" + QLIST, r"\1"),                                       # Decision</span> Q9.19 (...)
    (r"\b(A\d+)\s+" + QLIST, r"\1"),                                       # A7 Q7.53 -> A7
    (r"\s*\(" + QLIST + r" rule\)", ""),
    (r"\s*#\s*" + QLIST + r"\s*(?=\n|<)", ""),                             # code comment that is only Q refs
    (r"#\s*" + QLIST + r":\s*", "# "),                                     # # Q7.28: text
    (r",\s*" + QLIST + r"(?=\s*(?:\n|<))", ""),                          # RFC 9457, Q7.38
    (r"\s+in\s+" + QLIST, ""),                                             # block in Q12.83;
    (r"\bthe " + QLIST + r" guard", "the guard"),
    (r"Decisions (?:come from <code>conversation-log\.md</code>|are listed in the Appendix)\.\s*", ""),
    (r"\s*\(see Appendix\)", ""),
    (r"\s*This layer begins the worksheet\.", ""),
    (r";\s*(?=</span>)", ""),
    (r'\s*<span class="qs">\s*</span>', ""),
]
LIT = [  # process wording that must not appear in the spec (literal text -> replacement)
    (' <span class="qs">source: worksheet</span>', ""),
    ("Records stay in each layer's conversation log and in each artifact's decisions table. They move to ADR files", "Records move to ADR files"),
    (" (This is the worksheet reference scenario.)", ""),
    (" (Decision; whether all of this is recorded today is open, see Appendix.)", " (Decision.)"),
    ("The worksheet says: every requirement", "Every requirement"),
    (" (worksheet focus)", ""),
    (" Q = the worksheet question.", ""),
    ("4.1 ID (Q)", "4.1 ID"),
    (" (rationale in the appendix)", ""),
    (", with a rationale in the log", ""),
    ("Parts A and B of the log named components by responsibility. Part C then selected a technology for each component. ", ""),
    ('<text x="905" y="406">(sole owner)</text>', ""),
    ("The team evaluated the worksheet's candidate stack row by row. Each row maps to an ADR in section 6.5. One ADR can cover several rows.",
     "Each technology maps to an ADR in section 6.5. One ADR can cover several technologies."),
    (" The rule is the same as for assumptions: the owner is Dhanush, the sole owner of the project.", ""),
    ("Worksheet section C (backup and disaster recovery) is out of scope for V1, decided by Dhanush (2026-12-06).",
     "Backup and disaster recovery are out of scope for V1 (decided 2026-12-06)."),
    ("The worksheet's \"skills\" are the agents' tools. ", ""),
]
def clean(s):
    for a, b in LIT: s = s.replace(a, b)
    s = re.sub(r"<text[^>]*>Records stay in the conversation log[^<]*</text>\s*", "", s)
    s = re.sub(r"<tr><td>R13-16</td><td>ChatGPT pass.*?</tr>\s*", "", s, flags=re.S)
    s = drop_q_columns(s)
    for a, b in INLINE: s = re.sub(a, b, s)
    s = re.sub(r"<table>\s*<tr><th>Team</th>.*?</table>\s*", "", s, 1, re.S)               # header table
    s = re.sub(r"<h3>Required sections</h3>\s*<table>.*?</table>\s*", "", s, 1, re.S)     # required-sections table
    s = s.split("<h2>Acceptance checks before submission</h2>")[0]                          # tail: checks, reviewed-by, appendix
    s = re.sub(r'<p class="qs">\s*Answers:' + QL + r"\.?\s*</p>\s*", "", s)                 # pure "Answers" lines
    s = re.sub(r"Answers:" + QL + r"[.;]?\s*", "", s)                                       # "Answers" prefix in mixed lines
    return s

def load_parts():
    """Return ([(num, title, cleaned body html with unique ids)], shared css)."""
    parts, styles = [], []
    for f in files:
        src = open(f, encoding="utf-8").read()
        num, title = re.search(r"<h1>Artifact (\d+) - (.*?)</h1>", src).groups()
        styles.append(re.search(r"<style>(.*?)</style>", src, re.S).group(1))
        body = clean(re.search(r"<main>(.*)</main>", src, re.S).group(1))
        body = re.sub(r"<h1>.*?</h1>", "", body, 1)
        body = re.sub(r'\bid="([^"]+)"', lambda m: f'id="p{num}-{m[1]}"', body)           # unique ids per part
        body = re.sub(r'(href="#|url\(#)([^")]+)', lambda m: f"{m[1]}p{num}-{m[2]}", body)
        parts.append((num, title, body))
    # css: latest artifact's rules + extra rule lines from older ones (skip conflicting :root/main)
    seen, css = set(), []
    for st in [styles[-1]] + styles[:-1]:
        for l in st.splitlines():
            if l not in seen and not (st is not styles[-1] and re.match(r"(:root\{--bg|main\{)", l)):
                seen.add(l); css.append(l)
    css = "\n".join(css) + "\nsvg .lane rect{fill:var(--card);stroke:var(--line)}svg .lane rect:nth-child(even){fill:var(--bg)}svg .okln{fill:none;stroke:var(--ok);stroke-width:1.5}"
    return parts, css

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else f"{repo}/specs/ai-sre-combined-spec.html"
    parts, css = load_parts()
    toc = "".join(f'<li><a href="#part{n}">Part {n}. {t}</a></li>' for n, t, _ in parts)
    body = "".join(f'<section class="part"><h1 id="part{n}">Part {n}. {t}</h1>{b}</section>' for n, t, b in parts)
    open(out, "w", encoding="utf-8").write(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI SRE - Combined Specification</title><style>{css}\n.part{{break-before:page}}main{{max-width:1040px}}</style></head>
<body><main><h1>AI SRE - Combined Specification</h1><ol>{toc}</ol>{body}</main></body></html>""")
    print("wrote", out, os.path.getsize(out))
