"""Local web app: upload both companies' files, run the valuation automatically, then the
Registered Valuer approves the weights (gate 1) and signs off the ratio (gate 2).

Usage:  pip install -r requirements.txt
        python app.py            # opens http://127.0.0.1:8000
        python app.py --port 8080 --no-browser

Runs are saved under runs/<id>/ (inputs, state.json, report.md, workings.md). Only listens on
127.0.0.1, so it is not reachable from other computers.
"""
import argparse
import html
import json
import os
import re
import secrets
import threading
import webbrowser
from datetime import date, datetime
from email.parser import BytesParser
from email.policy import HTTP
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from src.ingest import InputError, build_company, read_peers
from src.report import build_report
from src.swap_ratio import consistency_checks, swap_ratio, weighted_value
from src.valuation import value_company
from src.valuer_report import APPROACHES, build_valuer_report, ratio_per_1000
from src.weight_advisor import suggest_pair
from src.fairness_review import review as fairness_review

ROOT = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(ROOT, "runs")
TEMPLATES = os.path.join(ROOT, "templates")
SAMPLES = os.path.join(TEMPLATES, "samples")
MAX_UPLOAD = 20 * 1024 * 1024
METHODS = ["market", "ccm", "dcf", "ecv", "nav"]
METHOD_NAMES = {k: lbl for _, ms in APPROACHES for k, lbl in ms}
ENGAGEMENT_FIELDS = [
    ("valuer_name", "Registered Valuer name"),
    ("valuer_reg_no", "IBBI registration no."),
    ("appointing_authority", "Appointing authority"),
    ("appointment_date", "Date of appointment"),
    ("other_experts", "Other experts relied on"),
    ("interest_disclosure", "Disclosure of interest or conflict"),
    ("inspections", "Inspections and investigations"),
]
RUN_ID = re.compile(r"^[a-f0-9]{12}$")
e = html.escape


# ---------------------------------------------------------------- pipeline

def default_weights():
    with open(os.path.join(ROOT, "data", "weights.json")) as f:
        return json.load(f)


def run_pipeline(files, engagement=None):
    """files: dict slot -> (filename, bytes) for a_xlsx, a_prices, b_xlsx, b_prices, peers.
    Returns (run_id, None) or (None, [problems]). Never guesses a missing input."""
    problems = []
    for slot, label in (("a_xlsx", "Transferee company workbook"), ("b_xlsx", "Transferor company workbook"),
                        ("peers", "Peer multiples CSV")):
        if slot not in files:
            problems.append(f"{label} was not uploaded")
    if problems:
        return None, problems

    companies = {}
    for s in ("a", "b"):
        xname, xdata = files[f"{s}_xlsx"]
        pname, pdata = files.get(f"{s}_prices", (None, None))
        try:
            companies[s] = build_company(xdata, s, pdata, xlsx_name=xname, prices_name=pname)
        except InputError as err:
            problems += err.problems
    try:
        peers = read_peers(files["peers"][1], source_name=files["peers"][0])
    except InputError as err:
        problems += err.problems
    if problems:
        return None, problems
    a, b = companies["a"], companies["b"]
    if a["valuation_date"] != b["valuation_date"]:
        return None, [f"Valuation dates differ: {a['name']} {a['valuation_date']}, "
                      f"{b['name']} {b['valuation_date']}. Both must be the same."]
    try:
        value_company(a, peers), value_company(b, peers)
    except (ValueError, ZeroDivisionError) as err:
        return None, [f"The valuation could not run: {err}"]

    run_id = secrets.token_hex(6)
    folder = os.path.join(RUNS, run_id, "inputs")
    os.makedirs(folder)
    sources = []
    descriptions = {"a_xlsx": f"financial information of {a['name']}",
                    "b_xlsx": f"financial information of {b['name']}",
                    "a_prices": f"daily share prices and volumes of {a['name']}",
                    "b_prices": f"daily share prices and volumes of {b['name']}",
                    "peers": "EV/EBITDA multiples of listed peers"}
    for slot, (name, data) in files.items():
        safe = f"{slot}_{re.sub(r'[^A-Za-z0-9._-]', '_', os.path.basename(name or slot))}"
        with open(os.path.join(folder, safe), "wb") as f:
            f.write(data)
        sources.append([os.path.basename(name or slot), descriptions[slot]])
    advice = suggest_pair(a, b, peers)
    state = {"created": datetime.now().isoformat(timespec="seconds"), "a": a, "b": b, "peers": peers,
             "weights": default_weights(), "engagement": engagement or {}, "approvals": {}, "sources": sources,
             "advice": advice,
             "company_weights": {"a": dict(advice["a"]["weights"]), "b": dict(advice["b"]["weights"])}}
    save(run_id, state)
    return run_id, None


def run_dir(run_id):
    if not RUN_ID.match(run_id or ""):
        raise KeyError(run_id)
    path = os.path.join(RUNS, run_id)
    if not os.path.isdir(path):
        raise KeyError(run_id)
    return path


def load(run_id):
    with open(os.path.join(run_dir(run_id), "state.json")) as f:
        return json.load(f)


def company_weights(state):
    """Weights used for each company: the valuer's (pre-filled with the AI suggestion)."""
    cw = state.get("company_weights")
    return cw if cw else {"a": state["weights"]["base"], "b": state["weights"]["base"]}


def current_review(state):
    cw = company_weights(state)
    return fairness_review(state["a"], state["b"], state["peers"], cw["a"], cw["b"], state.get("advice"))


def report_text(state, engagement=None):
    return build_valuer_report(state["a"], state["b"], state["peers"], state["weights"],
                               engagement=state["engagement"] if engagement is None else engagement,
                               approvals=state["approvals"], sources=[tuple(s) for s in state["sources"]],
                               company_weights=company_weights(state), advice=state.get("advice"),
                               review=current_review(state))


def save(run_id, state):
    path = os.path.join(RUNS, run_id)
    with open(os.path.join(path, "state.json"), "w") as f:
        json.dump(state, f, indent=2, default=str)
    a, b, peers, w = state["a"], state["b"], state["peers"], state["weights"]
    sources = [tuple(s) for s in state["sources"]]
    with open(os.path.join(path, "report.md"), "w") as f:
        f.write(report_text(state))
    with open(os.path.join(path, "workings.md"), "w") as f:
        f.write(build_report(a, b, peers, w, data_note="uploaded files"))


def approve_weights(state, form):
    """Gate 1. form: approver name and each company's weights in percent (w_a_<method>, w_b_<method>)."""
    by = form.get("by", "").strip()
    problems = [] if by else ["Enter the name of the person approving"]
    if form.get("confirm") != "yes":
        problems.append("Tick the box to approve the weights and key assumptions")
    new = {"a": {}, "b": {}}
    for slot in ("a", "b"):
        name = state[slot]["name"]
        for m in METHODS:
            try:
                new[slot][m] = float(form.get(f"w_{slot}_{m}", "").strip().rstrip("%")) / 100
                if new[slot][m] < 0:
                    problems.append(f"{name}: {METHOD_NAMES[m]} weight cannot be negative")
            except ValueError:
                problems.append(f"{name}: {METHOD_NAMES[m]} weight is not a number")
        if not problems and abs(sum(new[slot].values()) - 1) > 1e-6:
            problems.append(f"{name}: weights add up to {sum(new[slot].values()):.0%}; they must add up to 100%")
    if not problems:
        values = {s_: value_company(state[s_], state["peers"]) for s_ in ("a", "b")}
        for slot in ("a", "b"):
            missing = [METHOD_NAMES[m] for m in METHODS if m != "market" and new[slot][m] > 0
                       and values[slot][m][0] is None]
            if missing:
                problems.append(f"{state[slot]['name']}: {', '.join(missing)} has no value, so its weight must be 0")
    if problems:
        return problems
    advice = state.get("advice")
    changed = any(abs(new[sl][m] - (advice[sl]["weights"][m] if advice else state["weights"]["base"][m])) > 1e-9
                  for sl in ("a", "b") for m in METHODS)
    state["company_weights"] = new
    state["approvals"] = {"gate1": {"by": by, "at": now(), "weights_changed": changed}}
    return []


def sign_off(state, form):
    """Gate 2. Needs gate 1 first; records valuer, final ratio n:d and time."""
    if "gate1" not in state["approvals"]:
        return ["Approve the weights and assumptions first"]
    problems = []
    by, reg = form.get("by", "").strip(), form.get("reg_no", "").strip()
    if not by:
        problems.append("Enter the Registered Valuer's name")
    if not reg:
        problems.append("Enter the IBBI registration number")
    try:
        n, d = int(form.get("final_n", "")), int(form.get("final_d", ""))
        if n < 1 or d < 1:
            raise ValueError
    except ValueError:
        problems.append("Final ratio must be two whole numbers, e.g. 2 and 3")
        n = d = None
    if form.get("confirm") != "yes":
        problems.append("Tick the box to confirm you have reviewed the draft")
    trial = dict(state["engagement"], valuer_name=by or None, valuer_reg_no=reg or None)
    report = report_text(state, engagement=trial)
    todo = report.count("[TO COMPLETE]")
    if todo:
        problems.append(f"The report still has {todo} [TO COMPLETE] item(s). Fill them under 'Report details' first")
    if problems:
        return problems
    state["approvals"]["gate2"] = {"by": by, "reg_no": reg, "at": now(), "final_n": n, "final_d": d}
    state["engagement"].setdefault("valuer_name", by)
    state["engagement"].setdefault("valuer_reg_no", reg)
    return []


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- HTML
# Screens follow the FinValue wireframes (Figma "FinValue – Raw wireframes"):
# 1 Upload · 2 Checks & values · 3 Approve weights ◆ · 4 Ratio & fairness · 5 Details & sign-off ◆ · 6 Report

STEPS = [("upload", "1 Upload"), ("checks", "2 Checks & values"), ("weights", "3 Approve weights ◆"),
         ("ratio", "4 Ratio & fairness"), ("signoff", "5 Details & sign-off ◆"), ("report", "6 Report")]
SCREENS = [s for s, _ in STEPS[1:]]

CSS = """
*{box-sizing:border-box}
:root{--ink:#18181B;--ink2:#3F3F46;--mute:#71717A;--line:#D4D4D8;--soft:#F4F4F5;--bg:#FAFAFA;--blue:#1D4ED8;--blue-soft:#EFF6FF;
--green:#15803D;--green-soft:#F0FDF4;--amber:#B45309;--amber-soft:#FFFBEB;--red:#B91C1C;--red-soft:#FEF2F2}
body{margin:0;font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:#fff;font-size:15px;line-height:1.45}
a{color:var(--blue)}
.top{display:flex;flex-wrap:wrap;gap:14px;justify-content:space-between;align-items:center;padding:14px 32px;border-bottom:1px solid var(--line)}
.brand{display:flex;align-items:center;gap:14px}.logo{flex:none;width:38px;height:38px;border-radius:8px;background:var(--ink);color:#fff;
display:grid;place-items:center;font-weight:800;font-size:14px;letter-spacing:.02em}
.brand .n{font-weight:750;font-size:19px}.ctx{border-left:1px solid var(--line);padding-left:14px}.ctx .t{font-weight:600;font-size:14px}.ctx .s{font-size:13px;color:var(--mute)}
.tag{font-size:12px;padding:6px 10px;border:1px dashed var(--mute);border-radius:6px;color:var(--ink2)}.tag.lock{border-style:solid;border-color:var(--green);color:var(--green);background:var(--green-soft)}
.stepper{display:flex;flex-wrap:wrap;gap:8px;padding:12px 32px;background:var(--soft);border-bottom:1px solid var(--line);font-size:13px}
.stepper a,.stepper span{padding:7px 13px;border-radius:999px;border:1px solid #A1A1AA;color:var(--ink2);text-decoration:none;background:#fff}
.stepper .on{background:var(--ink);color:#fff;border-color:var(--ink);font-weight:600}.stepper .done{border-color:var(--green);color:var(--green)}
.stepper .off{opacity:.45;background:transparent}.stepper a:hover{border-color:var(--ink)}
.layout{max-width:1320px;margin:0 auto;padding:28px 32px 48px;display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:28px;align-items:start}
.layout.full{grid-template-columns:minmax(0,1fr)}
main{display:flex;flex-direction:column;gap:20px;min-width:0}
h1{margin:0;font-size:28px;letter-spacing:-.01em}h2{margin:0 0 10px;font-size:18px}h3{margin:0 0 8px;font-size:15px}
.lead{margin:6px 0 0;color:var(--mute)}.muted{color:var(--mute)}.small{font-size:13px}
.card{border:1px solid var(--line);border-radius:10px;padding:20px;background:#fff}.card.soft{background:var(--bg)}
.gate{border:2px solid var(--blue)}.gate .k{font-size:12px;font-weight:700;color:var(--blue);letter-spacing:.05em;text-transform:uppercase;margin-bottom:10px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px}
.stat{border:1px solid var(--line);border-radius:10px;padding:16px 18px}.stat b{display:block;font-size:26px;line-height:1.1}.stat span{font-size:13px;color:var(--mute)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px}
label{display:block;font-weight:500;margin:12px 0 5px;font-size:14px}
input[type=text],input[type=file],input[type=number],textarea{width:100%;font:inherit;padding:9px 10px;border:1px solid #A1A1AA;border-radius:6px;background:#fff}
input[type=file]{padding:7px;background:var(--bg)}textarea{min-height:64px}
.check{display:flex;gap:10px;align-items:flex-start;font-weight:400}.check input{width:18px;height:18px;margin-top:2px;flex:none}
button,.btn{font:inherit;font-weight:600;padding:11px 18px;border-radius:7px;border:1px solid var(--ink);background:var(--ink);color:#fff;cursor:pointer;text-decoration:none;display:inline-block}
.btn2{background:#fff;color:var(--ink);font-weight:500}button:disabled{background:#A1A1AA;border-color:#A1A1AA;cursor:not-allowed}
.actions{display:flex;flex-wrap:wrap;gap:10px;justify-content:space-between;align-items:center}
.row{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.wrap{overflow-x:auto;border:1px solid var(--line);border-radius:10px}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:10px 14px;text-align:left;border-top:1px solid #E4E4E7;vertical-align:top}
thead th{background:var(--soft);border-top:0;font-weight:600}td.n,th.n{text-align:right;white-space:nowrap}tr.tot td{background:var(--bg);font-weight:600}
td input[type=number]{width:84px;text-align:right;padding:6px 8px}
.ok{color:var(--green);font-weight:600}.bad{color:var(--red);font-weight:600}.warn{color:var(--amber);font-weight:600}
.err{border:1px solid var(--red);background:var(--red-soft);border-radius:10px;padding:14px 18px}.err li{margin:4px 0}
.note{border-radius:10px;padding:12px 16px;background:var(--green-soft);border:1px solid #BBF7D0}
.pill{display:inline-block;font-size:12.5px;font-weight:600;padding:4px 10px;border-radius:999px;border:1px solid #A1A1AA;color:var(--ink2);background:#fff;white-space:nowrap}
.pill.ok{border-color:var(--green);color:var(--green);background:var(--green-soft)}.pill.warn{border-color:var(--amber);color:#92400E;background:var(--amber-soft)}
.pill.bad{border-color:var(--red);color:var(--red);background:var(--red-soft)}
.big{font-size:52px;font-weight:750;line-height:1;letter-spacing:-.02em}
.range{position:relative;height:10px;border-radius:999px;background:linear-gradient(90deg,#E4E4E7,#A1A1AA);margin:26px 6px 8px}
.range i{position:absolute;top:-7px;width:3px;height:24px;background:var(--ink);border-radius:2px}
.range i::after{content:attr(data-l);position:absolute;top:-20px;left:50%;transform:translateX(-50%);font-size:12px;font-style:normal;font-weight:600;white-space:nowrap}
.rl{display:flex;justify-content:space-between;font-size:12.5px;color:var(--mute)}
.drop{border:1.5px dashed #A1A1AA;border-radius:10px;padding:14px;background:var(--bg)}
.drop+.drop{margin-top:12px}.drop .k{font-size:11.5px;font-weight:700;letter-spacing:.05em;color:var(--mute);text-transform:uppercase}
aside{position:sticky;top:16px;display:flex;flex-direction:column;gap:14px}
.panel{border:1px solid var(--line);border-radius:12px;background:var(--bg);padding:16px}
.panel .h{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px}.panel .h b{font-size:15px}
.panel .h small{font-size:10.5px;font-weight:700;letter-spacing:.06em;border:1px solid #A1A1AA;border-radius:4px;padding:2px 6px;color:var(--mute)}
.msg{background:#fff;border:1px solid #E4E4E7;border-radius:8px;padding:11px 13px;font-size:13.5px;margin-top:10px}
.msg:first-of-type{margin-top:0}.msg.m-ok{border-left:3px solid var(--green)}.msg.m-warn{border-left:3px solid var(--amber)}.msg.m-bad{border-left:3px solid var(--red)}
ul.list{margin:0;padding-left:18px}ul.list li{margin:5px 0}
.log{list-style:none;margin:0;padding:0;font-size:13.5px}.log li{padding:7px 0;border-top:1px solid #E4E4E7}.log li:first-child{border-top:0}
details summary{cursor:pointer;font-weight:500}
.paper{background:var(--soft);border-radius:12px;padding:28px}
.sheet{background:#fff;max-width:860px;margin:0 auto;padding:48px 56px;box-shadow:0 1px 3px rgba(0,0,0,.12);border-radius:4px;font-size:14px}
.sheet table{font-size:13px;margin:10px 0;border:1px solid #E4E4E7}.sheet h1{font-size:23px}.sheet h2{font-size:17px;margin-top:26px}
.sheet blockquote{margin:12px 0;padding:10px 14px;border-left:3px solid var(--blue);background:var(--blue-soft)}
.signed{border:1px solid var(--green);background:var(--green-soft);border-radius:8px;padding:12px 16px;margin-bottom:22px;font-size:14px}
code{background:var(--soft);padding:1px 5px;border-radius:4px}
@media (max-width:980px){.layout{grid-template-columns:minmax(0,1fr)}aside{position:static}}
@media print{.top,.stepper,aside,.noprint{display:none!important}.layout{padding:0;display:block}.paper{background:none;padding:0}.sheet{box-shadow:none;padding:0;max-width:none}}
"""


def fmt(x):
    return "NA" if x is None else f"{x:,.2f}"


def page(title, body, current="upload", run_id=None, state=None, aside="", problems=None):
    """Top bar, stepper, main column and (optional) FinValue side panel."""
    ap = (state or {}).get("approvals", {})
    g1, g2 = "gate1" in ap, "gate2" in ap
    order = [s for s, _ in STEPS]
    cur = order.index(current)
    done = {"upload": run_id is not None, "checks": run_id is not None and cur > 1,
            "weights": g1, "ratio": g1 and cur > 3 or g2, "signoff": g2, "report": False}
    reachable = {"upload": True, "checks": bool(run_id), "weights": bool(run_id), "ratio": bool(run_id) and g1,
                 "signoff": bool(run_id) and g1, "report": bool(run_id)}
    items = []
    for i, (slug, lbl) in enumerate(STEPS):
        cls = "on" if slug == current else "done" if done[slug] else "" if reachable[slug] else "off"
        text = ("✓ " if done[slug] and slug != current else "") + e(lbl)
        if slug == current or not reachable[slug] or (slug == "upload" and run_id):
            title_attr = " title='Approve the weights first'" if not reachable[slug] else ""
            items.append(f"<span class='{cls}'{title_attr}{' aria-current=step' if slug == current else ''}>{text}</span>")
        else:
            href = "/" if slug == "upload" else f"/run/{run_id}/{slug}"
            items.append(f"<a class='{cls}' href='{href}'>{text}</a>")
    if state:
        a, b = state["a"], state["b"]
        ctx = (f"<div class='ctx'><div class='t'>Share exchange ratio</div><div class='s'>{e(b['name'])} → {e(a['name'])}"
               f" · valuation date {e(a['valuation_date'])}</div></div>")
    else:
        ctx = "<div class='ctx'><div class='t'>Share exchange ratio</div><div class='s'>New valuation</div></div>"
    tag = ("<div class='tag lock'>✓ Signed off · locked</div>" if g2
           else "<div class='tag'>Draft · the Registered Valuer decides</div>")
    side = f"<aside>{aside}</aside>" if aside else ""
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
            f"content='width=device-width,initial-scale=1'><title>{e(title)} · FinValue</title><style>{CSS}</style></head><body>"
            f"<header class='top'><div class='brand'><div class='logo' aria-hidden='true'>FV</div><div class='n'>FinValue</div>{ctx}</div>{tag}</header>"
            f"<nav class='stepper' aria-label='Steps'>{''.join(items)}</nav>"
            f"<div class='layout{'' if aside else ' full'}'><main>{errors_html(problems)}{body}</main>{side}</div></body></html>")


def panel(title, msgs, badge="RULE-BASED", extra=""):
    """FinValue assistant panel: short notes worked out from the inputs (no chat until the LLM layer exists)."""
    body = "".join(f"<div class='msg m-{cls}'>{text}</div>" for cls, text in msgs)
    return (f"<div class='panel'><div class='h'><b>{e(title)}</b><small>{e(badge)}</small></div>{body}{extra}</div>")


def errors_html(problems):
    if not problems:
        return ""
    return ("<div class='err' role='alert'><strong>Please fix these and try again:</strong><ul>"
            + "".join(f"<li>{e(p)}</li>" for p in problems) + "</ul></div>")


def upload_page(problems=None):
    eng = "".join(f"<label for='{k}'>{e(lbl)} <span class='muted'>(optional)</span></label>"
                  f"<input type='text' id='{k}' name='{k}'>" for k, lbl in ENGAGEMENT_FIELDS[:4])

    def company(slot, title, sub):
        return f"""<div><h2>{title}</h2><p class='muted small' style='margin:-4px 0 12px'>{sub}</p>
<div class='drop'><div class='k'>Company workbook (.xlsx)</div>
<label for='{slot}_xlsx' class='small'>Filled from the FinValue template</label><input type='file' id='{slot}_xlsx' name='{slot}_xlsx' accept='.xlsx' required></div>
<div class='drop'><div class='k'>Share price history (.csv)</div>
<label for='{slot}_prices' class='small'>NSE/BSE download · not needed if unlisted</label><input type='file' id='{slot}_prices' name='{slot}_prices' accept='.csv'></div></div>"""
    body = f"""
<div><h1>Upload the company files</h1>
<p class='lead'>Once both companies and the peers are in, FinValue runs the checks, the five valuation methods,
suggests the weights with reasons, works out the ratio, reviews its fairness and drafts the report. The Registered
Valuer approves the weights and signs off.</p></div>
<form class='card' method='post' action='/run' enctype='multipart/form-data'>
<div class='grid'>
{company('a', 'Transferee company', 'Issues new shares')}
{company('b', 'Transferor company', 'Merges in')}
<div><h2>Peers</h2><p class='muted small' style='margin:-4px 0 12px'>Listed comparable companies</p>
<div class='drop'><div class='k'>Peer multiples (.csv)</div>
<label for='peers' class='small'>Columns: peer, ev_ebitda</label><input type='file' id='peers' name='peers' accept='.csv' required></div></div>
</div>
<p class='muted small' style='margin:16px 0 0'>Rates as 12% · amounts in INR crore · dates YYYY-MM-DD</p>
<details style='margin-top:14px'><summary>Report details (optional, can be added later)</summary><div class='grid'><div>{eng}</div></div></details>
<div class='actions' style='margin-top:20px'><span class='muted small'>New here? <a href='/files/company_template.xlsx'>Download the company workbook template</a></span>
<button type='submit'>Run valuation →</button></div>
</form>
<div class='card soft'><div class='actions'><div><h2 style='margin:0'>Try it with sample files</h2>
<p class='muted small' style='margin:4px 0 0'>Made-up companies: <a href='/files/samples/sample_company_a.xlsx'>company A</a>,
<a href='/files/samples/sample_prices_a.csv'>prices A</a>, <a href='/files/samples/sample_company_b.xlsx'>company B</a>,
<a href='/files/samples/sample_prices_b.csv'>prices B</a>, <a href='/files/samples/peers.csv'>peers</a>.</p></div>
<form method='post' action='/sample'><button class='btn btn2' type='submit'>Run with the sample files</button></form></div></div>
"""
    aside = panel("What to upload", [
        ("", "<b>One workbook per company</b> from the template: company details, financials, profit history, "
             "cash flow forecast (optional) and, for the weight suggestions, listing status, years of history and assets."),
        ("", "<b>Share price CSV</b> straight from NSE or BSE. FinValue works out the 90- and 10-day VWAP and the "
             "frequent-trading test. Skip it for an unlisted company."),
        ("", "<b>Peers CSV</b> with each listed peer's EV/EBITDA. With fewer than 3 peers the comparable-companies "
             "method gets no weight."),
        ("ok", "FinValue never fills in a missing value. Every gap is listed so you can fix the file."),
    ], badge="GUIDE", extra="<div class='msg m-warn' style='margin-top:10px'><b>Planned:</b> upload one annual report "
                              "PDF per company instead of the workbook.</div>")
    return page("Upload", body, current="upload", aside=aside, problems=problems)


def md_to_html(text):
    """Small Markdown renderer for the report: headings, tables, lists, quotes, bold, italic."""
    def inline(s):
        s = e(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
        return s
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[2:]]
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
                       + "</tbody></table>")
            continue
        m = re.match(r"^(#{1,3}) (.*)", line)
        if m:
            out.append(f"<h{len(m.group(1))}>{inline(m.group(2))}</h{len(m.group(1))}>")
        elif line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(f"<li>{inline(lines[i][2:])}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        elif re.match(r"^\d+\. ", line):
            items = []
            while i < len(lines) and re.match(r"^\d+\. ", lines[i]):
                items.append("<li>" + inline(re.sub(r"^\d+\. ", "", lines[i])) + "</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue
        elif line.startswith("> "):
            out.append(f"<blockquote>{inline(line[2:])}</blockquote>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
        i += 1
    return "\n".join(out)


def run_context(run_id, state):
    """Everything the run screens share, computed once from the saved state."""
    a, b, peers = state["a"], state["b"], state["peers"]
    cw = company_weights(state)
    va, vb = value_company(a, peers), value_company(b, peers)
    rva, rvb = weighted_value(va, cw["a"]), weighted_value(vb, cw["b"])
    r = swap_ratio(rva, rvb)
    n, d = ratio_per_1000(r)
    with open(os.path.join(run_dir(run_id), "report.md")) as f:
        report_md = f.read()
    return {"a": a, "b": b, "peers": peers, "cw": cw, "va": va, "vb": vb, "rva": rva, "rvb": rvb, "r": r,
            "n": n, "d": d, "advice": state.get("advice"), "ap": state["approvals"],
            "g1": state["approvals"].get("gate1"), "g2": state["approvals"].get("gate2"),
            "issues": consistency_checks(a, b), "report_md": report_md, "todo": report_md.count("[TO COMPLETE]"),
            "covered": report_md.count("| Covered |"), "eng": state["engagement"]}


def check_rows(a, b):
    """The consistency checks as table rows: (check, value A, value B, passed or None if not applicable)."""
    pct = lambda x: f"{x:.1%}"
    fa, fb = len(a.get("fcf_forecast") or []), len(b.get("fcf_forecast") or [])
    yrs = lambda k: f"{k} years" if k else "no forecast"
    return [
        ("Same valuation date", a["valuation_date"], b["valuation_date"], a["valuation_date"] == b["valuation_date"]),
        ("Same currency and units", a["currency"], b["currency"], a["currency"] == b["currency"]),
        ("Same terminal growth", pct(a["terminal_growth"]), pct(b["terminal_growth"]), a["terminal_growth"] == b["terminal_growth"]),
        ("WACC gap within 3 points", pct(a["wacc"]), pct(b["wacc"]), abs(a["wacc"] - b["wacc"]) <= 0.03),
        ("Same forecast period", yrs(fa), yrs(fb), (fa == fb) if fa and fb else None),
        ("WACC above terminal growth", f"{pct(a['wacc'])} > {pct(a['terminal_growth'])}",
         f"{pct(b['wacc'])} > {pct(b['terminal_growth'])}",
         a["wacc"] > a["terminal_growth"] and b["wacc"] > b["terminal_growth"]),
    ]


def short(name):
    return name.split()[0]


def checks_page(run_id, state, problems=None):
    c = run_context(run_id, state)
    a, b, va, vb = c["a"], c["b"], c["va"], c["vb"]
    rows = check_rows(a, b)
    applicable = [r for r in rows if r[3] is not None]
    passed = sum(1 for r in applicable if r[3])
    res = lambda ok: ("<span class='muted'>— not checked</span>" if ok is None
                      else "<span class='ok'>✓ Pass</span>" if ok else "<span class='bad'>✗ Fail</span>")
    trs = "".join(f"<tr><td>{e(t)}</td><td>{e(x)}</td><td>{e(y)}</td><td>{res(ok)}</td></tr>" for t, x, y, ok in rows)
    n_a = sum(1 for m in METHODS if va[m][0] is not None)
    n_b = sum(1 for m in METHODS if vb[m][0] is not None)
    vals = "".join(f"<tr><td>{e(METHOD_NAMES[m])}</td><td class='n'>{fmt(va[m][0])}</td><td class='n'>{fmt(vb[m][0])}</td></tr>"
                   for m in METHODS)
    status = ("<p class='ok' style='margin:0'>✓ All consistency checks passed</p>" if not c["issues"] else
              "<div class='err'><strong>Resolve before approving:</strong><ul>"
              + "".join(f"<li>{e(i)}</li>" for i in c["issues"]) + "</ul>Fix the input files and upload again, "
              "or explain the difference to the valuer.</div>")
    market = "".join(f"<div class='card soft'><h3>Market price data · {e(x['name'])}</h3><ul class='list small'>"
                     + "".join(f"<li>{e(t)}</li>" for t in x.get("market_notes", [])) + "</ul></div>"
                     for x in (a, b) if x.get("market_notes"))
    workings = "".join(f"<li><strong>{e(x['name'])}, {e(METHOD_NAMES[m])}:</strong> {e(v[m][1])}</li>"
                       for x, v in ((a, va), (b, vb)) for m in METHODS)
    body = f"""
<div><h1>Checks and values</h1><p class='lead'>Both valuations must use matching assumptions. Every value traces back to its workings.</p></div>
<div class='stats'><div class='stat'><b>{passed} / {len(applicable)}</b><span>checks passed</span></div>
<div class='stat'><b>{n_a} · {n_b}</b><span>methods with a value ({e(short(a['name']))} · {e(short(b['name']))})</span></div>
<div class='stat'><b class='{'bad' if c['issues'] else ''}'>{len(c['issues'])}</b><span>issues to resolve</span></div></div>
{status}
<div class='wrap'><table><thead><tr><th>Consistency check</th><th>{e(a['name'])}</th><th>{e(b['name'])}</th><th>Result</th></tr></thead><tbody>{trs}</tbody></table></div>
<div class='wrap'><table><thead><tr><th>Value per share (INR)</th><th class='n'>{e(a['name'])}</th><th class='n'>{e(b['name'])}</th></tr></thead><tbody>{vals}</tbody></table></div>
{market}
<details class='card soft'><summary>Workings: how each value was worked out</summary><ul class='list small' style='margin-top:10px'>{workings}</ul></details>
<div class='actions'><a class='btn btn2' href='/'>← New upload</a><a class='btn' href='/run/{run_id}/weights'>Review weights →</a></div>
"""
    msgs = []
    if c["issues"]:
        msgs.append(("bad", f"{len(c['issues'])} check(s) failed. The ratio can still be drafted, but the valuer must explain or fix them."))
    else:
        gap = abs(a["wacc"] - b["wacc"])
        msgs.append(("ok", f"All {len(applicable)} applicable checks pass. The WACC gap is {gap * 100:.1f} points, within the 3-point limit."))
    for x, v in ((a, va), (b, vb)):
        got = {m: v[m][0] for m in METHODS if v[m][0] is not None}
        if got:
            hi, lo = max(got, key=got.get), min(got, key=got.get)
            spread = got[hi] / got[lo] if got[lo] > 0 else None
            msgs.append(("warn" if spread and spread > 2 else "",
                         f"<b>{e(x['name'])}:</b> {e(METHOD_NAMES[hi])} gives the highest value ({fmt(got[hi])}), "
                         f"{e(METHOD_NAMES[lo])} the lowest ({fmt(got[lo])})"
                         + (f", a {spread:.1f}× spread." if spread else ".")))
        missing = [METHOD_NAMES[m] for m in METHODS if v[m][0] is None]
        if missing:
            msgs.append(("", f"<b>{e(x['name'])}:</b> no value for {e(', '.join(missing))}, so those get nil weight."))
    return page("Checks and values", body, "checks", run_id, state, panel("FinValue assistant", msgs), problems)


def weights_page(run_id, state, problems=None, form=None):
    c = run_context(run_id, state)
    a, b, adv, cw, g1, g2 = c["a"], c["b"], c["advice"], c["cw"], c["g1"], c["g2"]
    locked = "disabled" if g2 else ""

    def table(slot, x, v):
        ad = adv[slot] if adv else None
        trs = ""
        for m in METHODS:
            val = (form or {}).get(f"w_{slot}_{m}")
            val = val if val is not None else f"{cw[slot][m] * 100:g}"
            sug = f"{ad['weights'][m]:.0%}" if ad else "—"
            why = e(ad["reasons"][m]) if ad else ""
            trs += (f"<tr><td><strong>{e(METHOD_NAMES[m])}</strong><div class='muted small'>{why}</div></td>"
                    f"<td class='n'>{fmt(v[m][0])}</td><td class='n'>{sug}</td>"
                    f"<td class='n'><input type='number' step='any' min='0' max='100' name='w_{slot}_{m}' id='w_{slot}_{m}' "
                    f"data-slot='{slot}' data-m='{m}' value='{e(str(val))}' aria-label='{e(x['name'])} {e(METHOD_NAMES[m])} weight %' {locked}> %</td></tr>")
        conf = f" <span class='pill'>AI confidence {e(ad['confidence'])}</span>" if ad else ""
        return (f"<div><h3>{e(x['name'])}{conf}</h3><div class='wrap'><table><thead><tr><th>Method · why this weight</th>"
                f"<th class='n'>Value</th><th class='n'>Suggested</th><th class='n'>Your weight</th></tr></thead><tbody>{trs}"
                f"<tr class='tot'><td colspan='3'>Total</td><td class='n' id='tot_{slot}'>100%</td></tr></tbody></table></div></div>")

    gate_status = (f"<div class='note'><span class='ok'>✓ Approved by {e(g1['by'])} on {e(g1['at'])}</span>"
                   f"{' · weights changed from the AI suggestion' if g1['weights_changed'] else ' · AI suggestion accepted'}"
                   f"{'' if g2 else ' · you can change and re-approve until sign-off'}</div>" if g1 else "")
    by = (form or {}).get("by") or (g1 or {}).get("by") or c["eng"].get("valuer_name", "")
    vals_js = json.dumps({"a": {m: c["va"][m][0] for m in METHODS}, "b": {m: c["vb"][m][0] for m in METHODS}})
    body = f"""
<div><h1>Approve method weights</h1><p class='lead'>FinValue suggests each company's weights from its facts, with the reason
under each method. The Registered Valuer sets the final weights; each company's weights must add up to 100%.</p></div>
{gate_status}
<form class='card gate' method='post' action='/run/{run_id}/approve'>
<div class='k'>◆ Gate 1 · Registered Valuer approves the weights and assumptions</div>
<div style='display:flex;flex-direction:column;gap:22px'>{table('a', a, c['va'])}{table('b', b, c['vb'])}</div>
<div class='stats' style='margin-top:20px'>
<div class='stat'><b id='rv_a'>{fmt(c['rva'])}</b><span>Relative value · {e(a['name'])}</span></div>
<div class='stat'><b id='rv_b'>{fmt(c['rvb'])}</b><span>Relative value · {e(b['name'])}</span></div>
<div class='stat'><b id='ratio'>{c['n']} : {c['d']}</b><span>Ratio at these weights (<span id='ratio_x'>{c['r']:.4f}</span>)</span></div></div>
<div class='grid' style='margin-top:4px'><div><label for='g1_by'>Approved by</label>
<input type='text' id='g1_by' name='by' value='{e(by)}' {locked}></div></div>
<label class='check'><input type='checkbox' name='confirm' value='yes' {locked}> I approve these weights and the key
assumptions (WACC, growth, forecasts, normalisation adjustments).</label>
<div class='actions' style='margin-top:16px'><a class='btn btn2' href='/run/{run_id}/checks'>← Checks</a>
<div class='row'>{"<a class='btn btn2' href='/run/" + run_id + "/ratio'>Ratio →</a>" if g1 else ''}
<button type='submit' {locked}>{'Re-approve weights →' if g1 else 'Approve weights →'}</button></div></div>
</form>
<script>
(function(){{
var V={vals_js};
function wv(s){{var w={{}},t=0,ok=true;document.querySelectorAll('input[data-slot='+s+']').forEach(function(i){{
 var x=parseFloat(i.value);if(isNaN(x)){{ok=false;x=0}}w[i.dataset.m]=x/100;t+=x}});
 var tot=document.getElementById('tot_'+s);tot.textContent=(Math.round(t*100)/100)+'%'+(Math.abs(t-100)<1e-6?' ✓':' ✗');
 tot.className='n '+(Math.abs(t-100)<1e-6?'ok':'bad');if(!ok||Math.abs(t-100)>1e-6)return null;
 var v=V[s];if(v.market===null){{w.ccm+=w.market;w.market=0}}var sum=0;
 for(var m in w){{if(w[m]>0){{if(v[m]===null)return null;sum+=v[m]*w[m]}}}}return sum}}
function upd(){{var A=wv('a'),B=wv('b'),f=function(x){{return x===null?'—':x.toLocaleString('en-IN',{{minimumFractionDigits:2,maximumFractionDigits:2}})}};
 document.getElementById('rv_a').textContent=f(A);document.getElementById('rv_b').textContent=f(B);
 if(A&&B){{var r=B/A;document.getElementById('ratio_x').textContent=r.toFixed(4);
  document.getElementById('ratio').textContent=r<1?'1000 : '+Math.round(1000/r):Math.round(r*1000)+' : 1000'}}
 else{{document.getElementById('ratio').textContent='—';document.getElementById('ratio_x').textContent='fix the totals'}}}}
document.querySelectorAll('input[data-slot]').forEach(function(i){{i.addEventListener('input',upd)}});upd();
}})();
</script>
"""
    msgs = []
    if adv:
        for slot, x in (("a", a), ("b", b)):
            ad = adv[slot]
            top = sorted(METHODS, key=lambda m: -ad["weights"][m])
            lead = ", ".join(f"{METHOD_NAMES[m]} {ad['weights'][m]:.0%}" for m in top if ad["weights"][m] > 0)
            msgs.append(("ok" if ad["confidence"] == "High" else "warn" if ad["confidence"] == "Low" else "",
                         f"<b>{e(x['name'])}</b> · confidence {e(ad['confidence'])}<br>{e(lead)}"))
            if ad.get("override"):
                msgs.append(("", f"<b>{e(x['name'])}</b> is the listed issuer and the other company is unlisted, so "
                                 "SEBI's minimum issue price applies: 100% market price."))
        changes = [(x, t) for slot, x in (("a", a), ("b", b)) for t in adv[slot]["would_change"]]
        extra = ""
        if changes:
            extra = ("<div class='msg'><b>What would change the suggestion</b><ul class='list'>"
                     + "".join(f"<li><b>{e(short(x['name']))}:</b> {e(t)}</li>" for x, t in changes[:6]) + "</ul></div>")
        return page("Approve weights", body, "weights", run_id, state,
                    panel("FinValue assistant", msgs, extra=extra), problems)
    return page("Approve weights", body, "weights", run_id, state, "", problems)


def scenario_rows(state, c):
    """Ratio at the approved weights and at each fixed weight scenario (applied to both companies)."""
    out = [("approved", c["cw"]["a"], c["cw"]["b"], c["r"])]
    for name, w in state["weights"].get("scenarios", {}).items():
        try:
            r = swap_ratio(weighted_value(c["va"], w), weighted_value(c["vb"], w))
        except (ValueError, ZeroDivisionError):
            r = None
        out.append((name.replace("_", " "), w, w, r))
    return out


def ratio_page(run_id, state, problems=None):
    c = run_context(run_id, state)
    a, b, r, n, d = c["a"], c["b"], c["r"], c["n"], c["d"]
    rv = current_review(state)
    ws = lambda w: " / ".join(f"{w[m] * 100:g}" for m in METHODS)
    rows = scenario_rows(state, c)
    rs = [x[3] for x in rows if x[3] is not None]
    lo, hi = min(rs), max(rs)
    pos = lambda x: 50 if hi == lo else (x - lo) / (hi - lo) * 100
    marks = "".join(f"<i style='left:calc({pos(x[3]):.1f}% - 1px)' data-l='{'▲ approved' if x[0] == 'approved' else ''}'></i>"
                    for x in rows if x[3] is not None)
    trs = "".join(f"<tr{' class=tot' if nm == 'approved' else ''}><td>{e(nm)}</td><td>{ws(wa)}</td><td>{ws(wb)}</td>"
                  f"<td class='n'>{'not computable' if x is None else f'{x:.4f}'}</td>"
                  f"<td class='n'>{'—' if x is None else '%d : %d' % ratio_per_1000(x)}</td></tr>"
                  for nm, wa, wb, x in rows)
    sev_cls = {"fail": "bad", "major": "bad", "minor": "warn", "pass": "ok"}
    sev_lbl = {"fail": "Fail", "major": "Major", "minor": "Minor", "pass": "Pass"}
    frows = "".join(f"<tr><td class='{sev_cls[f['severity']]}'>{sev_lbl[f['severity']]}</td><td><strong>{e(f['title'])}</strong>"
                    f"<div class='muted small'>{e(f['detail'])}</div></td></tr>" for f in rv["findings"])
    qs = ("<h3 style='margin-top:16px'>Questions for the Registered Valuer</h3><ol class='small'>"
          + "".join(f"<li>{e(q)}</li>" for q in rv["questions"]) + "</ol>") if rv["questions"] else ""
    vcls = {"Fair": "ok", "Fair with reservations": "warn", "Not fair": "bad"}[rv["verdict"]]
    s = lambda k: "s" if k != 1 else ""
    body = f"""
<div><h1>Share exchange ratio</h1><p class='lead'>At the approved weights, stated the way real schemes state it: one side
fixed at 1000 shares. The valuer chooses the final ratio at sign-off.</p></div>
<div class='card'><div class='row' style='gap:24px'><span class='big'>{n} : {d}</span>
<span style='max-width:560px'>{n} equity share{s(n)} of <b>{e(a['name'])}</b> (₹{a['face_value']:g} each) for every {d} equity
share{s(d)} of <b>{e(b['name'])}</b> (₹{b['face_value']:g} each). Fractions are consolidated and sold by a trustee.</span></div>
<p class='muted small' style='margin:14px 0 0'>Computed {fmt(c['rvb'])} / {fmt(c['rva'])} = {r:.4f} · {n}:{d} = {n / d:.4f}</p></div>
<div class='card'><h2>Range across weight scenarios: {lo:.4f} to {hi:.4f}</h2>
<div class='range' role='img' aria-label='Ratio range from {lo:.4f} to {hi:.4f}'>{marks}</div>
<div class='rl'><span>{lo:.4f}</span><span>{hi:.4f}</span></div>
<div class='wrap' style='margin-top:16px'><table><thead><tr><th>Weight set</th><th>{e(short(a['name']))}: Market / CCM / DCF / ECV / NAV</th>
<th>{e(short(b['name']))}: Market / CCM / DCF / ECV / NAV</th><th class='n'>Shares of A per share of B</th><th class='n'>As 1000 : N</th></tr></thead>
<tbody>{trs}</tbody></table></div></div>
<div id='review' class='card'><div class='actions'><h2 style='margin:0'>AI fairness review</h2>
<span class='pill {vcls}'>{e(rv['verdict'])} · confidence {e(rv['confidence'])}</span></div>
<p class='muted small'>Supports the Registered Valuer, the Audit Committee and the merchant banker. It is not the statutory
fairness opinion, which must come from a SEBI-registered merchant banker. It updates whenever the weights change.</p>
<div class='wrap'><table><thead><tr><th style='width:90px'>Severity</th><th>Check and finding</th></tr></thead><tbody>{frows}</tbody></table></div>
{qs}</div>
<div class='actions'><a class='btn btn2' href='/run/{run_id}/weights'>← Change weights</a>
<a class='btn' href='/run/{run_id}/signoff'>Complete report details →</a></div>
"""
    majors = [f for f in rv["findings"] if f["severity"] in ("major", "fail")]
    msgs = [(vcls, f"<b>Verdict: {e(rv['verdict'])}</b> · confidence {e(rv['confidence'])}. "
                   + (f"{len(majors)} finding(s) need the valuer's attention." if majors else "No major findings."))]
    msgs += [("bad" if f["severity"] == "fail" else "warn", f"<b>{e(f['title'])}</b>") for f in majors[:4]]
    others = [x for x in rows[1:] if x[3] is not None]
    if others:
        up = max(others, key=lambda x: x[3]); dn = min(others, key=lambda x: x[3])
        msgs.append(("", f"Weighting <b>{e(up[0])}</b> raises the ratio to {up[3]:.4f}; <b>{e(dn[0])}</b> lowers it to {dn[3]:.4f}."))
    return page("Ratio and fairness", body, "ratio", run_id, state, panel("FinValue assistant", msgs), problems)


def signoff_page(run_id, state, problems=None):
    c = run_context(run_id, state)
    a, b, g1, g2, eng, n, d = c["a"], c["b"], c["g1"], c["g2"], c["eng"], c["n"], c["d"]
    locked = "disabled" if g2 else ""

    def field(k, lbl):
        if k in ("interest_disclosure", "inspections", "other_experts"):
            return f"<label for='{k}'>{e(lbl)}</label><textarea id='{k}' name='{k}' {locked}>{e(eng.get(k, ''))}</textarea>"
        return f"<label for='{k}'>{e(lbl)}</label><input type='text' id='{k}' name='{k}' value='{e(eng.get(k, ''))}' {locked}>"

    def desc(slot, x):
        k = f"{slot}_description"
        return (f"<label for='{k}'>Business description · {e(x['name'])}</label>"
                f"<textarea id='{k}' name='{k}' {locked}>{e(x.get('business_description', ''))}</textarea>")
    left = desc("a", a) + desc("b", b) + "".join(field(k, lbl) for k, lbl in ENGAGEMENT_FIELDS[2:4])
    right = "".join(field(k, lbl) for k, lbl in ENGAGEMENT_FIELDS[4:])
    covered = f"{c['covered']} of 12 Rule 8(3) items covered"
    if g2:
        gate2 = (f"<p class='ok'>✓ Signed off by {e(g2['by'])} ({e(g2['reg_no'])}) on {e(g2['at'])}: "
                 f"{g2['final_n']} shares of {e(a['name'])} for every {g2['final_d']} shares of {e(b['name'])}</p>"
                 f"<a class='btn' href='/run/{run_id}/report'>Open the final report →</a>")
    else:
        gate2 = f"""<form method='post' action='/run/{run_id}/signoff'>
<div class='grid'><div><label for='s_by'>Registered Valuer name</label><input type='text' id='s_by' name='by' value='{e(eng.get("valuer_name", ""))}'></div>
<div><label for='s_reg'>IBBI registration no.</label><input type='text' id='s_reg' name='reg_no' value='{e(eng.get("valuer_reg_no", ""))}'></div></div>
<label>Final ratio</label>
<div class='row'><input style='width:110px' type='number' min='1' name='final_n' value='{n}' aria-label='Shares of {e(a['name'])}'>
<span>shares of {e(short(a['name']))} for every</span><input style='width:110px' type='number' min='1' name='final_d' value='{d}' aria-label='Shares of {e(b['name'])}'>
<span>shares of {e(short(b['name']))}</span></div>
<label class='check'><input type='checkbox' name='confirm' value='yes'> I have reviewed the draft report and sign off this ratio.</label>
<div class='actions' style='margin-top:16px'><a class='btn btn2' href='/run/{run_id}/ratio'>← Ratio</a>
<button type='submit'>Sign off and open report →</button></div></form>"""
    body = f"""
<div><h1>Report details and sign-off</h1><p class='lead'>These items can't come from the files. Sign-off unlocks when
nothing in the report is left to complete.</p></div>
<form class='card' method='post' action='/run/{run_id}/details'>
<div class='actions'><h2 style='margin:0'>Rule 8(3) details</h2><span class='pill {'ok' if not c['todo'] else 'warn'}'>{covered}</span></div>
<div class='grid'><div>{left}</div><div>{right}</div></div>
<div class='row' style='margin-top:14px'><button class='btn btn2' type='submit' {locked}>Save details</button>
<span class='muted small'>{c['todo']} item(s) in the report still say [TO COMPLETE].</span></div></form>
<div id='gate2' class='card gate'><div class='k'>◆ Gate 2 · Registered Valuer signs off</div>{gate2}</div>
"""
    rv = current_review(state)
    tick = lambda ok: "ok" if ok else "warn"
    checklist = [
        (tick(g1), ("✓ Weights approved by " + e(g1["by"])) if g1 else "○ Weights not approved yet"),
        (tick(not c["todo"]), "✓ All report details filled" if not c["todo"] else f"○ {c['todo']} report item(s) to complete"),
        (tick(rv["verdict"] == "Fair"), f"{'✓' if rv['verdict'] == 'Fair' else '!'} AI fairness review: {e(rv['verdict'])}"),
        (tick(eng.get("valuer_reg_no") or g2), "✓ IBBI registration no. given" if eng.get("valuer_reg_no") or g2
         else "○ IBBI registration no. needed"),
    ]
    n_checks = len([r for r in check_rows(a, b) if r[3] is not None])
    log = [f"Inputs loaded · {len(state['sources'])} files",
           f"Consistency checks · {n_checks - len(c['issues'])} of {n_checks} passed",
           f"Gate 1 · weights approved by {g1['by']}" if g1 else "Gate 1 · waiting",
           f"Gate 2 · signed off by {g2['by']}" if g2 else "Gate 2 · waiting"]
    aside = (panel("Before you sign", checklist, badge="CHECKLIST")
             + "<div class='panel'><div class='h'><b>Decision log</b></div><ul class='log'>"
             + "".join(f"<li>{e(x)}</li>" for x in log) + "</ul>"
             "<p class='muted small' style='margin:10px 0 0'>After sign-off the run is locked. Changing anything needs a new upload.</p></div>")
    return page("Details and sign-off", body, "signoff", run_id, state, aside, problems)


def report_page(run_id, state, problems=None):
    c = run_context(run_id, state)
    g2 = c["g2"]
    title = "Final report" if g2 else "Draft report"
    status = ("<span class='pill ok'>✓ Signed off · locked</span>" if g2 else
              f"<span class='pill warn'>Draft · {c['todo']} item(s) to complete</span>")
    body = f"""
<div class='actions noprint'><div class='row'><h1>{title}</h1>{status}</div>
<div class='row'><a class='btn btn2' href='/run/{run_id}/workings.md'>Download workings</a>
<a class='btn btn2' href='/run/{run_id}/inputs.json'>Download inputs</a>
<a class='btn btn2' href='/run/{run_id}/report.md'>Download report (.md)</a>
<button type='button' onclick='window.print()'>Print / save as PDF</button></div></div>
{'' if g2 else f"<p class='muted noprint' style='margin:0'>This is the draft the valuer reads before signing. <a href='/run/{run_id}/signoff'>Go to details and sign-off →</a></p>"}
<div class='paper'><article class='sheet'><p class='muted small' style='margin:0 0 6px'>Prepared with FinValue</p>
{md_to_html(c['report_md'])}</article></div>
"""
    return page(title, body, "report", run_id, state, "", problems)


SCREEN_PAGES = {"checks": checks_page, "weights": weights_page, "ratio": ratio_page,
                "signoff": signoff_page, "report": report_page}


def default_screen(state):
    ap = state["approvals"]
    return "report" if "gate2" in ap else "ratio" if "gate1" in ap else "checks"


# ---------------------------------------------------------------- HTTP

class Handler(BaseHTTPRequestHandler):
    server_version = "FinValue/1.0"

    def log_message(self, fmt, *args):  # quieter console
        pass

    def send(self, code, body, ctype="text/html; charset=utf-8", extra=None):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, to):
        self.send_response(303)
        self.send_header("Location", to)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def not_found(self):
        self.send(404, page("Not found", "<h1>Not found</h1><p><a href='/'>Back to upload</a></p>"))

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/":
            return self.send(200, upload_page())
        if path.startswith("/files/"):
            rel = path[len("/files/"):]
            allowed = {"company_template.xlsx", "share_prices_template.csv"}
            if os.path.isdir(SAMPLES):
                allowed |= {f"samples/{n}" for n in os.listdir(SAMPLES)}
            if rel not in allowed:
                return self.not_found()
            with open(os.path.join(TEMPLATES, rel), "rb") as f:
                data = f.read()
            ctype = ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                     if rel.endswith(".xlsx") else "text/csv; charset=utf-8")
            return self.send(200, data, ctype, {"Content-Disposition": f"attachment; filename={os.path.basename(rel)}"})
        m = re.match(r"^/run/([a-f0-9]{12})(?:/(report\.md|workings\.md|inputs\.json|"
                     r"checks|weights|ratio|signoff|report))?$", path)
        if m:
            try:
                state = load(m.group(1))
            except (KeyError, FileNotFoundError):
                return self.not_found()
            run_id, what = m.groups()
            if what is None:
                return self.redirect(f"/run/{run_id}/{default_screen(state)}")
            if what in SCREEN_PAGES:
                if what in ("ratio", "signoff") and "gate1" not in state["approvals"]:
                    return self.redirect(f"/run/{run_id}/weights")
                return self.send(200, SCREEN_PAGES[what](run_id, state))
            if m.group(2) == "inputs.json":
                data = json.dumps({k: state[k] for k in ("a", "b", "peers", "weights")}, indent=2)
                return self.send(200, data, "application/json",
                                 {"Content-Disposition": "attachment; filename=inputs.json"})
            with open(os.path.join(run_dir(m.group(1)), m.group(2)), "rb") as f:
                return self.send(200, f.read(), "text/markdown; charset=utf-8",
                                 {"Content-Disposition": f"attachment; filename={m.group(2)}"})
        return self.not_found()

    def read_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_UPLOAD:
            raise ValueError("Upload is larger than 20 MB")
        return self.rfile.read(length)

    def do_POST(self):
        path = self.path.split("?")[0]
        try:
            body = self.read_body()
        except ValueError as err:
            return self.send(413, upload_page([str(err)]))
        if path == "/run":
            files, fields = parse_multipart(self.headers.get("Content-Type", ""), body)
            engagement = {k: fields.get(k, "").strip() for k, _ in ENGAGEMENT_FIELDS if fields.get(k, "").strip()}
            run_id, problems = run_pipeline(files, engagement)
            return self.redirect(f"/run/{run_id}") if run_id else self.send(400, upload_page(problems))
        if path == "/sample":
            files = {}
            for slot, name in (("a_xlsx", "sample_company_a.xlsx"), ("a_prices", "sample_prices_a.csv"),
                               ("b_xlsx", "sample_company_b.xlsx"), ("b_prices", "sample_prices_b.csv"),
                               ("peers", "peers.csv")):
                with open(os.path.join(SAMPLES, name), "rb") as f:
                    files[slot] = (name, f.read())
            run_id, problems = run_pipeline(files)
            return self.redirect(f"/run/{run_id}") if run_id else self.send(400, upload_page(problems))
        m = re.match(r"^/run/([a-f0-9]{12})/(approve|signoff|details)$", path)
        if not m:
            return self.not_found()
        run_id, action = m.groups()
        try:
            state = load(run_id)
        except (KeyError, FileNotFoundError):
            return self.not_found()
        form = {k: v[0] for k, v in parse_qs(body.decode("utf-8"), keep_blank_values=True).items()}
        if "gate2" in state["approvals"]:
            return self.send(409, report_page(run_id, state, ["This valuation is signed off and can no longer be changed. Start a new upload."]))
        if action == "approve":
            problems = approve_weights(state, form)
        elif action == "signoff":
            problems = sign_off(state, form)
        else:
            for k, _ in ENGAGEMENT_FIELDS:
                v = form.get(k, "").strip()
                if v:
                    state["engagement"][k] = v
                else:
                    state["engagement"].pop(k, None)
            for slot in ("a", "b"):
                v = form.get(f"{slot}_description", "").strip()
                if v:
                    state[slot]["business_description"] = v
                else:
                    state[slot].pop("business_description", None)
            problems = []
        if problems:
            if action == "approve":
                return self.send(400, weights_page(run_id, state, problems, form))
            return self.send(400, signoff_page(run_id, state, problems))
        save(run_id, state)
        nxt = {"approve": "ratio", "signoff": "report", "details": "signoff#gate2"}[action]
        return self.redirect(f"/run/{run_id}/{nxt}")


def parse_multipart(content_type, body):
    """Return (files {name: (filename, bytes)}, fields {name: str}). Empty file inputs are skipped."""
    if not content_type.startswith("multipart/form-data"):
        return {}, {}
    msg = BytesParser(policy=HTTP).parsebytes(b"Content-Type: " + content_type.encode() + b"\r\n\r\n" + body)
    files, fields = {}, {}
    for part in msg.iter_parts():
        name = part.get_param("name", header="content-disposition")
        filename = part.get_filename()
        data = part.get_payload(decode=True) or b""
        if filename is not None:
            if filename and data:
                files[name] = (filename, data)
        elif name:
            fields[name] = data.decode("utf-8", "replace")
    return files, fields


def make_server(port=8000):
    os.makedirs(RUNS, exist_ok=True)
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--no-browser", action="store_true")
    args = p.parse_args()
    httpd = make_server(args.port)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"FinValue running at {url}  (Ctrl+C to stop)")
    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
