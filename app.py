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
from src.weight_advisor import NAMES as ADVISOR_NAMES, STRENGTH, suggest_pair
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

CSS = """
*{box-sizing:border-box}body{margin:0;font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;color:#18181B;background:#fff;font-size:15px}
header{display:flex;flex-wrap:wrap;gap:12px;justify-content:space-between;align-items:center;padding:16px 32px;border-bottom:1px solid #D4D4D8}
header .t{font-weight:700}header .s{font-size:13px;color:#52525B}.tag{font-size:12px;padding:6px 10px;border:1px dashed #71717A;border-radius:4px;color:#3F3F46}
nav{display:flex;flex-wrap:wrap;gap:8px;padding:14px 32px;background:#F4F4F5;border-bottom:1px solid #D4D4D8;font-size:13px}
nav span{padding:7px 12px;border-radius:999px;border:1px solid #A1A1AA;color:#3F3F46}nav span.on{background:#18181B;color:#fff;border-color:#18181B;font-weight:600}nav span.done{border-color:#15803D;color:#15803D}
main{max-width:1180px;margin:0 auto;padding:28px 32px;display:flex;flex-direction:column;gap:22px}
h1{margin:0;font-size:26px}h2{margin:0 0 10px;font-size:18px}.muted{color:#52525B}
.card{border:1px solid #D4D4D8;border-radius:8px;padding:20px}.gate{border:2px solid #1D4ED8}.gate .k{font-size:12px;font-weight:700;color:#1D4ED8;letter-spacing:.05em;text-transform:uppercase;margin-bottom:8px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}
label{display:block;font-weight:500;margin:10px 0 4px;font-size:14px}input[type=text],input[type=file],input[type=number],textarea{width:100%;font:inherit;padding:9px;border:1px solid #A1A1AA;border-radius:6px;background:#fff}
textarea{min-height:60px}.check{display:flex;gap:8px;align-items:flex-start;font-weight:400}.check input{width:18px;height:18px;margin-top:2px}
button,.btn{font:inherit;font-weight:600;padding:11px 18px;border-radius:6px;border:0;background:#1D4ED8;color:#fff;cursor:pointer;text-decoration:none;display:inline-block}
.btn2{background:#fff;color:#18181B;border:1px solid #18181B;font-weight:500}button:disabled{background:#A1A1AA;cursor:not-allowed}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:9px 12px;text-align:left;border-top:1px solid #E4E4E7}th{background:#F4F4F5}td.n,th.n{text-align:right}
.wrap{overflow-x:auto;border:1px solid #D4D4D8;border-radius:8px}.ok{color:#15803D;font-weight:600}.bad{color:#B91C1C;font-weight:600}
.err{border:1px solid #B91C1C;background:#FEF2F2;border-radius:8px;padding:14px 18px}.err li{margin:4px 0}
.big{font-size:44px;font-weight:700;line-height:1}.report{background:#FAFAFA;max-height:640px;overflow:auto}
.report table{font-size:13px;margin:8px 0}.report h1{font-size:22px}.report h2{font-size:17px;margin-top:22px}
.row{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.pill{display:inline-block;font-size:13px;font-weight:600;padding:4px 10px;border-radius:999px;border:1px solid #A1A1AA;color:#3F3F46}
.pill.ok{border-color:#15803D;color:#15803D}.pill.warn{border-color:#B45309;color:#92400E}.pill.bad{border-color:#B91C1C;color:#B91C1C}
h3{font-size:15px}code{background:#F4F4F5;padding:1px 5px;border-radius:4px}
"""


def page(title, body, step=None, done=(), sub=""):
    steps = ["1 Upload", "2 Checks, values & AI weights", "3 Approve weights ◆", "4 Fairness review, report & sign-off ◆"]
    nav = "".join(f'<span class="{"on" if i == step else "done" if i in done else ""}">'
                  f'{"✓ " if i in done else ""}{s}</span>' for i, s in enumerate(steps, 1))
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
            f"content='width=device-width,initial-scale=1'><title>{e(title)}</title><style>{CSS}</style></head><body>"
            f"<header><div><div class='t'>FinValue</div><div class='s'>{e(sub)}</div></div>"
            f"<div class='tag'>Draft tool · the Registered Valuer decides</div></header>"
            f"<nav aria-label='Steps'>{nav}</nav><main>{body}</main></body></html>")


def errors_html(problems):
    if not problems:
        return ""
    return ("<div class='err' role='alert'><strong>Please fix these and try again:</strong><ul>"
            + "".join(f"<li>{e(p)}</li>" for p in problems) + "</ul></div>")


def upload_page(problems=None):
    eng = "".join(f"<label for='{k}'>{e(lbl)} <span class='muted'>(optional)</span></label>"
                  f"<input type='text' id='{k}' name='{k}'>" for k, lbl in ENGAGEMENT_FIELDS[:4])
    body = f"""
<div><h1>Upload the company files</h1>
<p class='muted'>Everything runs automatically once you click Run: checks, five valuation methods, weighting,
the share exchange ratio and a draft report in the registered valuer format. The valuer then approves the
weights and signs off.</p></div>
{errors_html(problems)}
<form class='card' method='post' action='/run' enctype='multipart/form-data'>
<div class='grid'>
 <div><h2>Transferee company</h2><p class='muted'>Issues new shares</p>
  <label for='a_xlsx'>Company workbook (.xlsx)</label><input type='file' id='a_xlsx' name='a_xlsx' accept='.xlsx' required>
  <label for='a_prices'>Share price history (.csv, NSE/BSE) <span class='muted'>(recommended)</span></label><input type='file' id='a_prices' name='a_prices' accept='.csv'></div>
 <div><h2>Transferor company</h2><p class='muted'>Merges in</p>
  <label for='b_xlsx'>Company workbook (.xlsx)</label><input type='file' id='b_xlsx' name='b_xlsx' accept='.xlsx' required>
  <label for='b_prices'>Share price history (.csv, NSE/BSE) <span class='muted'>(recommended)</span></label><input type='file' id='b_prices' name='b_prices' accept='.csv'></div>
 <div><h2>Peers</h2><p class='muted'>Listed comparable companies</p>
  <label for='peers'>Peer multiples (.csv: peer, ev_ebitda)</label><input type='file' id='peers' name='peers' accept='.csv' required></div>
</div>
<details style='margin-top:16px'><summary>Report details (optional, can be added later)</summary><div class='grid'><div>{eng}</div></div></details>
<div class='row' style='margin-top:20px'><button type='submit'>Run valuation →</button></div>
</form>
<div class='card'><h2>Templates and samples</h2>
<p>Fill one <a href='/files/company_template.xlsx'>company workbook template</a> per company. Download each company's
share price history from NSE or BSE as CSV (columns like <code>Date</code>, <code>Average Price</code> or
<code>Close Price</code>, <code>Total Traded Quantity</code>): the app works out the 90-trading-day VWAP and tests
whether the share is frequently traded (at least 10% of shares traded in 240 trading days).</p>
<p>Sample files (made-up): <a href='/files/samples/sample_company_a.xlsx'>company A</a>,
<a href='/files/samples/sample_prices_a.csv'>prices A</a>, <a href='/files/samples/sample_company_b.xlsx'>company B</a>,
<a href='/files/samples/sample_prices_b.csv'>prices B</a>, <a href='/files/samples/peers.csv'>peers</a>.</p>
<form method='post' action='/sample'><button class='btn btn2' type='submit'>Run with the sample files</button></form></div>
"""
    return page("Upload", body, step=1)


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


def run_page(run_id, state, problems=None, focus=None):
    a, b, peers = state["a"], state["b"], state["peers"]
    cw = company_weights(state)
    advice = state.get("advice")
    rv = current_review(state)
    ap = state["approvals"]
    va, vb = value_company(a, peers), value_company(b, peers)
    rva, rvb = weighted_value(va, cw["a"]), weighted_value(vb, cw["b"])
    r = swap_ratio(rva, rvb)
    n, d = ratio_per_1000(r)
    issues = consistency_checks(a, b)
    g1, g2 = ap.get("gate1"), ap.get("gate2")
    fn, fd = (g2["final_n"], g2["final_d"]) if g2 else (n, d)
    done = (1, 2) + ((3,) if g1 else ()) + ((4,) if g2 else ())
    step = 4 if g1 else 3

    rows = "".join(f"<tr><td>{e(METHOD_NAMES[m])}</td><td class='n'>{'NA' if va[m][0] is None else f'{va[m][0]:,.2f}'}</td>"
                   f"<td class='n'>{cw['a'][m]:.0%}</td>"
                   f"<td class='n'>{'NA' if vb[m][0] is None else f'{vb[m][0]:,.2f}'}</td><td class='n'>{cw['b'][m]:.0%}</td></tr>"
                   for m in METHODS)

    def advice_card(slot, c):
        if not advice:
            return ""
        ad = advice[slot]
        trs = "".join(f"<tr><td>{e(ADVISOR_NAMES[m])}</td><td class='n'><strong>{ad['weights'][m]:.0%}</strong></td>"
                      f"<td>{e(ad['reasons'][m])}</td></tr>" for m in METHODS)
        ch = ("<p class='muted' style='margin-top:10px'><strong>What would change this:</strong></p><ul>"
              + "".join(f"<li>{e(x)}</li>" for x in ad["would_change"]) + "</ul>") if ad["would_change"] else ""
        return (f"<div><h3 style='margin:0 0 8px'>{e(c['name'])} <span class='pill'>confidence {e(ad['confidence'])}</span></h3>"
                f"<div class='wrap'><table><thead><tr><th>Method</th><th class='n'>Suggested</th><th>Why</th></tr></thead>"
                f"<tbody>{trs}</tbody></table></div>{ch}</div>")
    sev_cls = {"fail": "bad", "major": "bad", "minor": "muted", "pass": "ok"}
    sev_lbl = {"fail": "Fail", "major": "Major", "minor": "Minor", "pass": "Pass"}
    review_rows = "".join(f"<tr><td class='{sev_cls[x['severity']]}'>{sev_lbl[x['severity']]}</td><td>{e(x['title'])}</td>"
                          f"<td>{e(x['detail'])}</td></tr>" for x in rv["findings"])
    review_q = ("<p style='margin-top:12px'><strong>Questions for the Registered Valuer</strong></p><ol>"
                + "".join(f"<li>{e(q)}</li>" for q in rv["questions"]) + "</ol>") if rv["questions"] else ""
    verdict_cls = {"Fair": "ok", "Fair with reservations": "warn", "Not fair": "bad"}[rv["verdict"]]
    workings = "".join(f"<li><strong>{e(c['name'])}, {e(METHOD_NAMES[m])}:</strong> {e(v[m][1])}</li>"
                       for c, v in ((a, va), (b, vb)) for m in METHODS)
    market_notes = "".join(f"<li><strong>{e(c['name'])}:</strong> {e(n_)}</li>"
                           for c in (a, b) for n_ in c.get("market_notes", []))
    checks = ("<p class='ok'>✓ All consistency checks passed</p>" if not issues else
              "<ul>" + "".join(f"<li class='bad'>{e(i)}</li>" for i in issues) + "</ul>"
              "<p class='muted'>Fix the input files and upload again, or explain the difference to the valuer before approving.</p>")

    locked = "disabled" if g2 else ""
    def winputs(slot):
        sug = advice[slot]["weights"] if advice else {}
        return "".join(
            f"<div><label for='w_{slot}_{m}'>{e(METHOD_NAMES[m])} (%)"
            + (f" <span class='muted'>· suggested {sug[m]:.0%}</span>" if advice else "")
            + f"</label><input type='number' step='any' min='0' max='100' id='w_{slot}_{m}' name='w_{slot}_{m}' "
            f"value='{cw[slot][m] * 100:g}' {locked}></div>" for m in METHODS)
    gate1 = (f"<p class='ok'>✓ Approved by {e(g1['by'])} on {e(g1['at'])}"
             f"{' (weights changed from defaults)' if g1['weights_changed'] else ''}</p>" if g1 else "")
    eng = state["engagement"]
    def eng_field(k, lbl):
        if k in ("interest_disclosure", "inspections", "other_experts"):
            return f"<label for='{k}'>{e(lbl)}</label><textarea id='{k}' name='{k}'>{e(eng.get(k, ''))}</textarea>"
        return f"<label for='{k}'>{e(lbl)}</label><input type='text' id='{k}' name='{k}' value='{e(eng.get(k, ''))}'>"
    def desc_field(slot, c):
        k = f"{slot}_description"
        return (f"<label for='{k}'>Business description: {e(c['name'])}</label>"
                f"<textarea id='{k}' name='{k}'>{e(c.get('business_description', ''))}</textarea>")
    eng_left = desc_field("a", a) + desc_field("b", b) + "".join(eng_field(k, lbl) for k, lbl in ENGAGEMENT_FIELDS[:2])
    eng_right = "".join(eng_field(k, lbl) for k, lbl in ENGAGEMENT_FIELDS[2:])
    with open(os.path.join(run_dir(run_id), "report.md")) as f:
        report_md = f.read()
    todo = report_md.count("[TO COMPLETE]")

    if g2:
        gate2 = (f"<p class='ok'>✓ Signed off by {e(g2['by'])} ({e(g2['reg_no'])}) on {e(g2['at'])}: "
                 f"{g2['final_n']} shares of {e(a['name'])} for every {g2['final_d']} of {e(b['name'])}</p>")
    else:
        dis = "" if g1 else "disabled"
        gate2 = f"""
<form method='post' action='/run/{run_id}/signoff'>
<div class='grid'><div><label for='s_by'>Registered Valuer name</label><input type='text' id='s_by' name='by' value='{e(eng.get("valuer_name", ""))}' {dis}></div>
<div><label for='s_reg'>IBBI registration no.</label><input type='text' id='s_reg' name='reg_no' value='{e(eng.get("valuer_reg_no", ""))}' {dis}></div></div>
<label>Final ratio: shares of {e(a['name'])} for every … shares of {e(b['name'])}</label>
<div class='row'><input style='width:110px' type='number' min='1' name='final_n' value='{n}' aria-label='Shares of transferee' {dis}>
<span>for every</span><input style='width:110px' type='number' min='1' name='final_d' value='{d}' aria-label='Shares of transferor' {dis}></div>
<label class='check'><input type='checkbox' name='confirm' value='yes' {dis}> I have reviewed the draft report and sign off this ratio.</label>
<div class='row' style='margin-top:12px'><button type='submit' {dis}>Sign off</button>
{'' if g1 else "<span class='muted'>Approve the weights first.</span>"}</div></form>"""

    body = f"""
<div class='row' style='justify-content:space-between'><h1>{e(b['name'])} → {e(a['name'])}</h1>
<a class='btn btn2' href='/'>New upload</a></div>
{errors_html(problems)}
<div class='card'><h2>Recommended share exchange ratio {'(signed off)' if g2 else '(draft)'}</h2>
<div class='row'><span class='big'>{fn} : {fd}</span>
<span>{fn} equity share{'s' if fn != 1 else ''} of {e(a['name'])} ({e(f"₹{a['face_value']:g}")} each) for every {fd} equity share{'s' if fd != 1 else ''} of {e(b['name'])} ({e(f"₹{b['face_value']:g}")} each)</span></div>
<p class='muted'>Computed {rvb:,.2f} / {rva:,.2f} = {r:.4f}; stated as {n} : {d} ({n / d:.4f}), the real-practice format with one side fixed at 1000 shares.</p></div>
<div class='card'><h2>Consistency checks</h2>{checks}</div>
<div class='card'><h2>Value per share by method (INR)</h2><div class='wrap'><table><thead><tr><th>Method</th>
<th class='n'>{e(a['name'])}</th><th class='n'>Weight</th><th class='n'>{e(b['name'])}</th><th class='n'>Weight</th></tr></thead><tbody>{rows}
<tr><td><strong>Relative value per share</strong></td><td class='n'><strong>{rva:,.2f}</strong></td><td class='n'>100%</td><td class='n'><strong>{rvb:,.2f}</strong></td><td class='n'>100%</td></tr>
</tbody></table></div>
<details style='margin-top:12px'><summary>Market price data</summary><ul>{market_notes}</ul></details>
<details style='margin-top:8px'><summary>Workings (every number traced to the inputs)</summary><ul>{workings}</ul></details></div>
<div class='card'><h2>AI suggested weights, with reasons</h2>
<p class='muted'>FinValue reads each company's facts (listing, trading, peers, forecasts, earnings history, assets) and suggests
how much each method deserves. The Registered Valuer decides; the weights below are pre-filled with these suggestions.</p>
<div class='grid'>{advice_card('a', a)}{advice_card('b', b)}</div></div>
<form id='gate1' class='card gate' method='post' action='/run/{run_id}/approve'>
<div class='k'>◆ Gate 1 · Registered Valuer approves each company's weights</div>{gate1}
<p class='muted'>Each company has its own weights; each set must add up to 100%. Changing weights after sign-off is not possible.</p>
<div class='grid'><div><h3>{e(a['name'])}</h3>{winputs('a')}</div><div><h3>{e(b['name'])}</h3>{winputs('b')}</div></div>
<label for='g1_by'>Approved by</label><input type='text' id='g1_by' name='by' value='{e((g1 or {}).get("by", eng.get("valuer_name", "")))}' {locked}>
<div class='row' style='margin-top:12px'><button type='submit' {locked}>{'Re-approve' if g1 else 'Approve weights'}</button>
{"<span class='muted'>Re-approving clears a later sign-off.</span>" if g1 and not g2 else ''}</div></form>
<div id='review' class='card'><div class='row' style='justify-content:space-between'><h2>AI fairness review</h2>
<span class='pill {verdict_cls}'>{e(rv['verdict'])} · confidence {e(rv['confidence'])}</span></div>
<p class='muted'>An AI review to support the valuer, the Audit Committee and the merchant banker. It is not the statutory
fairness opinion, which must come from a SEBI-registered merchant banker. It updates when the weights change.</p>
<div class='wrap'><table><thead><tr><th>Severity</th><th>Check</th><th>Finding</th></tr></thead><tbody>{review_rows}</tbody></table></div>
{review_q}</div>
<form class='card' method='post' action='/run/{run_id}/details'><h2>Report details</h2>
<p class='muted'>{todo} item(s) in the report still say [TO COMPLETE]. Fill them here; the report updates.</p>
<div class='grid'><div>{eng_left}</div><div>{eng_right}</div></div>
<div class='row' style='margin-top:12px'><button class='btn btn2' type='submit' {locked}>Save details</button></div></form>
<div id='gate2' class='card gate'><div class='k'>◆ Gate 2 · Registered Valuer signs off</div>{gate2}</div>
<div class='card'><div class='row' style='justify-content:space-between'><h2>Draft report (valuer format)</h2>
<div class='row'><a class='btn btn2' href='/run/{run_id}/report.md'>Download report (.md)</a>
<a class='btn btn2' href='/run/{run_id}/workings.md'>Download workings (.md)</a>
<a class='btn btn2' href='/run/{run_id}/inputs.json'>Download parsed inputs (.json)</a></div></div>
<div class='card report'>{md_to_html(report_md)}</div></div>
"""
    return page("Valuation", body, step=step, done=done,
                sub=f"{b['name']} → {a['name']} · valuation date {a['valuation_date']}")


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
        m = re.match(r"^/run/([a-f0-9]{12})(?:/(report\.md|workings\.md|inputs\.json))?$", path)
        if m:
            try:
                state = load(m.group(1))
            except (KeyError, FileNotFoundError):
                return self.not_found()
            if m.group(2) is None:
                return self.send(200, run_page(m.group(1), state))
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
            return self.send(409, run_page(run_id, state, ["This valuation is signed off and can no longer be changed. Start a new upload."]))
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
            return self.send(400, run_page(run_id, state, problems))
        save(run_id, state)
        anchor = {"approve": "#gate2", "signoff": "#gate2", "details": "#gate2"}[action]
        return self.redirect(f"/run/{run_id}{anchor}")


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
