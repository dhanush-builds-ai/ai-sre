# Build the "AI SRE Blueprint" GitHub Pages site into docs/ from the 13 artifacts.
# Reuses tools/combine_specs.py for the content clean-up. Source artifacts are never modified.
# Usage: python3 tools/build_site.py      (then: Settings > Pages > main branch, /docs folder)
import os, re, sys, subprocess, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import combine_specs as cs

TITLE = "AI SRE Blueprint"
SUB = "From alert to approved, verified recovery: a design spec for an AI SRE"
DESC = ("A 13-part design spec for an AI SRE: requirements, threat model, architecture, data, workflows, "
        "agent design, safe remediation and evaluation. 107 diagrams. The agent never touches production.")
BASE = "https://dhanush-builds-ai.github.io/ai-sre/"
REPO = "https://github.com/dhanush-builds-ai/ai-sre"
OUT = os.path.join(cs.repo, "docs")

TAKE = {
 "1": "Alerts already work. The unsolved cost is what happens after the alert.",
 "2": "V1 scope: Python only, one tenant, a dummy app, and hard budgets.",
 "3": "How software fails and what an engineer checks. The ground truth for tests.",
 "4": "34 requirements, each with a measure and a pass or fail criterion.",
 "5": "Every input the model reads is untrusted. Controls come before any action.",
 "6": "A modular monolith in four containers. Approvals are signed outside the agent.",
 "7": "Schemas, API, events, outbox and idempotency rules.",
 "8": "A durable state machine with retries, approval waits and cancel within 10 s.",
 "9": "A coordinator with read-only tools. Every hypothesis cites its evidence.",
 "10": "One inference gateway, two providers, and a reviewer model that differs.",
 "11": "Patch schema, sandbox, signed approval, and verified recovery.",
 "12": "Metrics, tracing, evaluation and failure drills.",
 "13": "Repository structure, milestones and the test plan.",
}
PRINCIPLES = [
 ("The agent never touches production", "It holds no production credentials. Every write goes through checks and human approval that run outside the agent."),
 ("A human approves every change", "A fix is a pull request that a human merges. A recovery redeploys the last known-good artifact or restores the previous config."),
 ("Recovery is verified", "Success means the alert's own condition clears for the whole watch window. A claim without data is never recorded."),
 ("A human can always stop it", "Cancel and take-over stop an incident within 10 seconds. Silence is never approval."),
]
PATHS = [
 ("5-minute read", "The idea and the main diagrams.", [("1", "Product at a glance"), ("6", "Architecture"), ("11", "Safe remediation")]),
 ("Engineer", "Build it.", [("6", "Architecture"), ("7", "Data and API"), ("8", "Workflows"), ("9", "Agent"), ("13", "Plan")]),
 ("Security reviewer", "Check the trust boundaries.", [("5", "Threat model"), ("6", "Architecture"), ("11", "Safe remediation"), ("12", "Evaluation")]),
]

parts, spec_css = cs.load_parts()
allbody = "".join(b for _, _, b in parts)
def n(p): return len(set(re.findall(p, allbody)))
STATS = [(str(len(parts)), "parts"), (str(allbody.count("<svg")), "diagrams"),
         (str(n(r"\b(?:FR|NFR|QR)-\d+")), "requirements"), (str(n(r"\bAB-\d+")), "abuse cases"),
         (str(n(r"\bSC-\d+")), "security controls"), (str(n(r"\bADR-\d+")), "architecture decisions")]

def slug_h2(num, body):
    heads, k = [], [0]
    def f(m):
        k[0] += 1; i = f"p{num}-s{k[0]}"
        heads.append((i, re.sub(r"<[^>]+>", " ", m[2]).strip()))
        return f'<h2 id="{i}"{m[1]}>{m[2]}</h2>'
    return re.sub(r"<h2([^>]*)>(.*?)</h2>", f, body, flags=re.S), heads

def head(title, desc, page, depth=""):
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="dark"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}">
<meta property="og:type" content="website"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<meta property="og:image" content="{BASE}assets/og.png"><meta property="og:url" content="{BASE}{page}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title}"><meta name="twitter:description" content="{desc}"><meta name="twitter:image" content="{BASE}assets/og.png">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<script>try{{var t=localStorage.getItem('theme')||'dark';document.documentElement.dataset.theme=t}}catch(e){{}}</script>
<link rel="stylesheet" href="assets/spec.css"><link rel="stylesheet" href="assets/site.css"></head>"""

def topbar(home=False):
    return f"""<header class="top"><button class="navbtn" aria-label="Menu">&#9776;</button>
<a class="brand" href="index.html"><span class="logo">&#9672;</span> {TITLE}</a>
<span class="sp"></span><a class="gh" href="{REPO}">GitHub</a><button class="theme" aria-label="Toggle dark mode">&#9680;</button></header>"""

def part_nav(cur):
    return "".join(f'<a href="part-{int(n_):02d}.html"{" class=cur" if n_ == cur else ""}><b>{int(n_):02d}</b> {t}</a>' for n_, t, _ in parts)

os.makedirs(f"{OUT}/assets", exist_ok=True)
open(f"{OUT}/.nojekyll", "w").close()
open(f"{OUT}/assets/spec.css", "w").write(spec_css)
shutil.copy(os.path.join(os.path.dirname(__file__), "site_assets", "site.css"), f"{OUT}/assets/site.css")
shutil.copy(os.path.join(os.path.dirname(__file__), "site_assets", "site.js"), f"{OUT}/assets/site.js")
shutil.copy(os.path.join(os.path.dirname(__file__), "site_assets", "favicon.svg"), f"{OUT}/assets/favicon.svg")

# ---- part pages
for i, (num, title, body) in enumerate(parts):
    body, heads = slug_h2(num, body)
    prev = parts[i - 1] if i else None
    nxt = parts[i + 1] if i + 1 < len(parts) else None
    pn = lambda p, d: (f'<a class="{d}" href="part-{int(p[0]):02d}.html"><small>{"Previous" if d == "prev" else "Next"}</small>Part {p[0]}. {p[1]}</a>' if p else "<span></span>")
    sec = "".join(f'<a href="#{h}">{t}</a>' for h, t in heads)
    html = f"""{head(f"Part {num}. {title} - {TITLE}", TAKE[num], f"part-{int(num):02d}.html")}
<body>{topbar()}<div class="shell"><nav class="side"><div class="lbl">Parts</div>{part_nav(num)}<div class="lbl">On this page</div><div class="toc">{sec}</div></nav>
<main><header class="cover"><div class="pn">{int(num):02d}</div><div><div class="kick">Part {num} of {len(parts)}</div><h1>{title}</h1><p>{TAKE[num]}</p></div></header>
{body}<div class="pager">{pn(prev, "prev")}{pn(nxt, "next")}</div></main></div>
<div class="lb" hidden></div><script src="assets/site.js"></script></body></html>"""
    open(f"{OUT}/part-{int(num):02d}.html", "w", encoding="utf-8").write(html)

# ---- landing page
fig = re.search(r'<div class="fig">.*?</div>\s*<p class="cap">.*?</p>', parts[0][2], re.S)[0]
stats = "".join(f'<div><b>{v}</b><span>{l}</span></div>' for v, l in STATS)
princ = "".join(f"<div class=card><h3>{h}</h3><p>{p}</p></div>" for h, p in PRINCIPLES)
paths = "".join(f'<div class=card><h3>{t}</h3><p>{d}</p><ol>' + "".join(f'<li><a href="part-{int(p):02d}.html">Part {p}. {l}</a></li>' for p, l in ls) + "</ol></div>" for t, d, ls in PATHS)
grid = "".join(f'<a class="pcard" href="part-{int(nm):02d}.html"><b>{int(nm):02d}</b><h3>{t}</h3><p>{TAKE[nm]}</p></a>' for nm, t, _ in parts)
index = f"""{head(f"{TITLE}: {SUB}", DESC, "")}
<body class="home">{topbar(True)}
<section class="hero"><div class="in"><span class="badge">Design complete &middot; implementation not started</span>
<h1>{TITLE}</h1><p class="lead">{SUB}.</p>
<p class="cta"><a class="btn" href="part-01.html">Start reading</a><a class="btn alt" href="{REPO}">View on GitHub</a></p>
<div class="stats">{stats}</div></div></section>
<main class="land"><h2>Four rules the whole design follows</h2><div class="cards">{princ}</div>
<h2>The product on one page</h2>{fig}
<h2>Pick a reading path</h2><div class="cards three">{paths}</div>
<h2>All 13 parts</h2><div class="pgrid">{grid}</div>
<p class="foot">Reference scenario for every part: a deployment changes a config value, the Python web app returns HTTP 500 errors, and monitoring detects it. V1 runs against a dummy application with simulated failures. It uses no real incident data.</p></main>
<div class="lb" hidden></div><script src="assets/site.js"></script></body></html>"""
open(f"{OUT}/index.html", "w", encoding="utf-8").write(index)

# ---- social card (1200x630) rendered with headless Chrome
card = f"""<html><body style="margin:0;width:1200px;height:630px;background:linear-gradient(135deg,#0b1f3f,#1f5fbf);color:#fff;font-family:system-ui,sans-serif;display:flex;flex-direction:column;justify-content:center;padding:0 90px;box-sizing:border-box">
<div style="font-size:26px;letter-spacing:.12em;text-transform:uppercase;opacity:.75">Design spec &middot; 13 parts &middot; {allbody.count('<svg')} diagrams</div>
<div style="font-size:112px;font-weight:800;line-height:1.05;margin:18px 0">{TITLE}</div>
<div style="font-size:38px;opacity:.92;max-width:900px;line-height:1.3">{SUB}</div>
<div style="margin-top:44px;font-size:28px;opacity:.85">The agent never touches production.</div></body></html>"""
tmp = f"{OUT}/assets/_card.html"; open(tmp, "w").write(card)
chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
if os.path.exists(chrome):
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1200,630",
                    f"--screenshot={OUT}/assets/og.png", "file://" + tmp], check=True, capture_output=True)
os.remove(tmp)
print("site written to", OUT)
