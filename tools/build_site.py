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
<html lang="en" data-theme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}">
<meta property="og:type" content="website"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<meta property="og:image" content="{BASE}assets/og.png"><meta property="og:url" content="{BASE}{page}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title}"><meta name="twitter:description" content="{desc}"><meta name="twitter:image" content="{BASE}assets/og.png">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<script>try{{var t=localStorage.getItem('sre-theme')||'light';document.documentElement.dataset.theme=t}}catch(e){{}}</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/spec.css"><link rel="stylesheet" href="assets/site.css"></head>"""

def icon(d): return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{d}</svg>'
PULSE = icon('<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>')
ARROW = icon('<path d="M5 12h14M13 6l6 6-6 6"/>')

def topbar(home=False):
    return f"""<header class="top"><button class="navbtn" aria-label="Menu">{icon('<path d="M4 6h16M4 12h16M4 18h16"/>')}</button>
<a class="brand" href="index.html"><span class="logo">{PULSE}</span>{TITLE}</a>
<a class="tl" href="part-01.html">Read</a><a class="tl" href="index.html#parts">Contents</a><a class="tl" href="app/">Console mockup</a><a class="tl" href="{REPO}">GitHub</a>
<span class="sp"></span><button class="theme" aria-label="Toggle dark mode">{icon('<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9z"/>')}</button>
</header>"""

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
<main><header class="cover"><div class="kick"><i>Part {int(num):02d} / {len(parts)}</i>{len(heads)} sections · {body.count("<svg")} diagrams</div><h1>{title}</h1><p>{TAKE[num]}</p></header>
{body}<div class="pager">{pn(prev, "prev")}{pn(nxt, "next")}</div></main></div>
<div class="lb" hidden></div><script src="assets/site.js"></script></body></html>"""
    open(f"{OUT}/part-{int(num):02d}.html", "w", encoding="utf-8").write(html)

# ---- landing page: a technical blueprint cover, not a product page
FLOW = [
 ("Intake", "A monitoring alert or an engineer's report opens an incident. An alert with the same service, environment and rule joins the open incident.", "3 run at once; more wait, ordered by severity then arrival", "7, 8"),
 ("Investigate", "Code collects the baseline evidence. The investigator then reads logs, metrics, changes and code through read-only tools.", "100 tool calls · 30 model requests · 20 min", "9, 10"),
 ("Diagnose", "The diagnoser names one cause and cites evidence for every claim. A critic on a different model accepts, revises or escalates.", "1 diagnoser revision · critic model ≠ main model", "9"),
 ("Approve", "A human approves the exact action. The approval is signed and bound to the action hash. No approval, no write.", "backup approver 10 min (SEV1) · expiry 24 h", "11"),
 ("Execute and verify", "Only the executor writes: redeploy the last known-good build, or restore the previous config. A fix is a PR the human merges.", "the alert's signals must return to the baseline", "8, 11"),
]
CONSTANTS = [
 ("Concurrent incidents", "3", "More wait in a queue of 20, by severity then arrival", "7"),
 ("Model budget per incident", "USD 10", "Or 20 GPU-minutes with self-hosted models", "2, 7"),
 ("Tool calls / model requests", "100 / 30", "A rejected tool call counts", "9"),
 ("Input tokens per incident", "300k", "Plus 64k output tokens", "10"),
 ("Investigation / incident time", "20 min / 90 min", "Time that waits for a human does not count", "8"),
 ("Cancel and take-over", "≤ 10 s", "A write already applying finishes and is verified first", "8"),
 ("Approval valid after decision", "30 min / 24 h", "Recovery / fix · single use", "11"),
 ("Fix revisions", "3", "Then the incident escalates to a human", "9, 11"),
]
INVARIANTS = [(f"I{i+1}", h, p) for i, (h, p) in enumerate(PRINCIPLES)]
fig = re.search(r'<div class="fig">.*?</div>\s*<p class="cap">.*?</p>', parts[0][2], re.S)[0]
fig = re.sub(r'<p class="cap">(.*?)</p>', r'<p class="cap"><b>Figure 1.</b> \1</p>', fig.replace('<p class="cap">Figure 1.', '<p class="cap">'), 1, flags=re.S)
plink = lambda refs: " ".join(f'<a href="part-{int(r):02d}.html">{int(r):02d}</a>' for r in refs.split(", "))
meta = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in [
 ("Status", "Design complete · implementation not started"), ("Owner", "Dhanush"),
 ("Scope", "V1 · single tenant · Python apps · Docker · modular monolith · PostgreSQL"),
 ("Interfaces", "CLI · HTTP API · web dashboard"),
 ("Models", "Anthropic (main) · OpenAI (reviewer) · one inference gateway · no automatic fallback"),
 ("Test target", "A dummy Python web app with simulated failures · no real incident data")])
stats = "".join(f'<div><b>{v}</b><span>{l}</span></div>' for v, l in STATS)
flow = "".join(f'<tr><td class="n">{i+1}</td><td><b>{t}</b><div class="d">{d}</div></td><td class="lim">{k}</td><td class="refs">{plink(r)}</td></tr>' for i, (t, d, k, r) in enumerate(FLOW))
consts = "".join(f'<tr><td>{a}</td><td class="val">{v}</td><td class="d">{n}</td><td class="refs">{plink(r)}</td></tr>' for a, v, n, r in CONSTANTS)
inv = "".join(f'<li><span class="id">{i}</span><div><b>{h}</b><p>{p}</p></div></li>' for i, h, p in INVARIANTS)
toc = "".join(f'<a class="trow" href="part-{int(nm):02d}.html"><span class="n">{int(nm):02d}</span><span class="t">{t}</span><span class="d">{TAKE[nm]}</span><span class="c">{b.count("<svg")} fig</span></a>' for nm, t, b in parts)
index = f"""{head(f"{TITLE}: {SUB}", DESC, "")}
<body class="home">{topbar(True)}
<header class="cov"><div class="wrap">
<div class="docid">DESIGN SPECIFICATION · AI-SRE · V1</div>
<h1>{TITLE}</h1>
<p class="lead">{SUB}. The platform investigates an incident, proves the cause with evidence, and proposes a recovery. A human approves every production write. The agent never touches production.</p>
<dl class="meta">{meta}</dl>
<div class="stats">{stats}</div>
<div class="covcta"><a class="btn" href="part-01.html">Read Part 1 {ARROW}</a><a class="btn alt" href="app/#incident">Open the console mockup</a><a class="btn alt" href="{REPO}">Source on GitHub</a></div>
</div></header>
<main class="wrap doc">
<section><h2><span class="sn">1</span>Reference scenario</h2>
<p>Every part of the spec uses one scenario. A deployment changes a config value. The Python web app returns HTTP 500 errors. Monitoring detects the errors and sends an alert. The figure below shows the product for this scenario on one page.</p>
<div class="figwrap">{fig}</div></section>

<section><h2><span class="sn">2</span>Control flow</h2>
<p>An incident moves through five steps. Each step has a hard limit. When a limit is reached, the platform stops, keeps every record and escalates to a human.</p>
<table class="spec"><thead><tr><th>#</th><th>Step</th><th>Limit</th><th>Parts</th></tr></thead><tbody>{flow}</tbody></table></section>

<section><h2><span class="sn">3</span>Console mockup</h2>
<p>The mockup plays the reference scenario in the operator console. It follows the event model, the state machine and the approval rules of the spec. Select any event to see what happened and what it caused.</p>
<div class="shot"><div class="chrome"><i></i><i></i><i></i><span>ai-sre console · INC-0042</span></div>
<div class="frame"><iframe src="app/#incident" title="Console mockup" loading="lazy" tabindex="-1" aria-hidden="true"></iframe></div>
<a class="over" href="app/#incident"><span class="btn">Open the interactive mockup {ARROW}</span></a></div>
<p class="cap"><b>Figure 2.</b> Incident INC-0042 waits for approval of a config restore. The fix PR runs at the same time. The data is simulated.</p></section>

<section><h2><span class="sn">4</span>Invariants</h2>
<p>Every design decision is checked against these rules. A decision that breaks one is rejected.</p>
<ol class="inv">{inv}</ol></section>

<section><h2><span class="sn">5</span>Design constants</h2>
<p>These values are provisional system settings. A platform admin changes them, and each change writes an audit event.</p>
<table class="spec"><thead><tr><th>Constant</th><th>Value</th><th>Note</th><th>Parts</th></tr></thead><tbody>{consts}</tbody></table></section>

<section id="parts"><h2><span class="sn">6</span>Contents</h2>
<p>Thirteen parts. Each part is built from the parts before it.</p>
<div class="toc">{toc}</div></section>
</main>
<footer class="foot"><div class="wrap"><span>{TITLE} · {len(parts)} parts · {allbody.count("<svg")} diagrams</span><span><a href="part-01.html">Part 1</a> · <a href="app/">Console mockup</a> · <a href="{REPO}">GitHub</a></span></div></footer>
<div class="lb" hidden></div><script src="assets/site.js"></script></body></html>"""
open(f"{OUT}/index.html", "w", encoding="utf-8").write(index)

# ---- social card (1200x630) rendered with headless Chrome
card = f"""<html><head><link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;600&display=swap" rel="stylesheet"></head><body style="margin:0;width:1200px;height:630px;background:#09090b radial-gradient(900px 420px at 80% -10%,rgba(124,58,237,.45),transparent 70%);color:#fafafa;font-family:Geist,system-ui,sans-serif;display:flex;flex-direction:column;justify-content:center;padding:0 90px;box-sizing:border-box">
<div style="font-size:26px;letter-spacing:.12em;text-transform:uppercase;opacity:.75">Design spec &middot; 13 parts &middot; {allbody.count('<svg')} diagrams</div>
<div style="font-size:104px;font-weight:600;letter-spacing:-4px;line-height:1.05;margin:18px 0">{TITLE}</div>
<div style="font-size:38px;opacity:.92;max-width:900px;line-height:1.3">{SUB}</div>
<div style="margin-top:44px;font-size:30px;font-weight:600;background:linear-gradient(90deg,#a78bfa,#60a5fa);-webkit-background-clip:text;color:transparent">The agent never touches production.</div></body></html>"""
tmp = f"{OUT}/assets/_card.html"; open(tmp, "w").write(card)
chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
if os.path.exists(chrome):
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1200,630", "--virtual-time-budget=4000",
                    f"--screenshot={OUT}/assets/og.png", "file://" + tmp], check=True, capture_output=True)
os.remove(tmp)
print("site written to", OUT)
