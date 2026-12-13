"""Swap-ratio valuation agent, feature 1 (two methods, weighting check).

Reads made-up data for two companies, values each on market price (VWAP)
and net asset value (NAV), combines them with the weights the human set,
and writes a traced draft report. Standard library only. No network.

The code does every calculation. A registered valuer reviews and decides.
"""

import csv
import datetime
import os
import sys

MIN_DAYS = 30
MAX_WINDOW = 250
REQUIRED_COLUMNS = [
    "company", "role", "shares_outstanding", "net_assets_inr", "window_days",
    "weight_market_pct", "weight_nav_pct", "date", "close", "volume",
]
META_COLUMNS = [
    "role", "shares_outstanding", "net_assets_inr", "window_days",
    "weight_market_pct", "weight_nav_pct",
]


class ValidationError(Exception):
    """A plain-English reason the run must stop. No ratio is produced."""


def _number(text, name, line, cast=float):
    try:
        return cast(text.strip())
    except (ValueError, AttributeError):
        raise ValidationError(
            "Line %d: '%s' must be a number, but it reads '%s'." % (line, name, text)
        )


def load_companies(path):
    """Task 1: read and validate the input file. Returns a dict of companies."""
    try:
        handle = open(path, newline="", encoding="utf-8")
    except OSError:
        raise ValidationError("The input file '%s' could not be opened." % path)
    with handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValidationError("The input file is empty.")
        missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise ValidationError(
                "The input file is missing these columns: " + ", ".join(missing) + "."
            )
        rows = []
        for line, row in enumerate(reader, start=2):
            for column in REQUIRED_COLUMNS:
                if row[column] is None or row[column].strip() == "":
                    raise ValidationError(
                        "Line %d: the field '%s' is empty." % (line, column)
                    )
            rows.append((line, row))

    companies = {}
    for line, row in rows:
        name = row["company"].strip()
        meta = {
            "role": row["role"].strip().lower(),
            "shares_outstanding": _number(row["shares_outstanding"], "shares_outstanding", line, int),
            "net_assets_inr": _number(row["net_assets_inr"], "net_assets_inr", line),
            "window_days": _number(row["window_days"], "window_days", line, int),
            "weight_market_pct": _number(row["weight_market_pct"], "weight_market_pct", line),
            "weight_nav_pct": _number(row["weight_nav_pct"], "weight_nav_pct", line),
        }
        try:
            day = datetime.date.fromisoformat(row["date"].strip())
        except ValueError:
            raise ValidationError(
                "Line %d: the date '%s' is not a valid YYYY-MM-DD date." % (line, row["date"])
            )
        close = _number(row["close"], "close", line)
        volume = _number(row["volume"], "volume", line)
        if close <= 0:
            raise ValidationError("Line %d: the closing price must be above zero." % line)
        if volume < 0:
            raise ValidationError("Line %d: the volume cannot be negative." % line)

        if name not in companies:
            companies[name] = {"meta": meta, "days": [], "first_line": line, "last_line": line}
        else:
            for key, value in meta.items():
                if companies[name]["meta"][key] != value:
                    raise ValidationError(
                        "Line %d: '%s' is %s here but was %s on an earlier line. "
                        "Company details must be the same on every row."
                        % (line, key, value, companies[name]["meta"][key])
                    )
        companies[name]["days"].append({"date": day, "close": close, "volume": volume, "line": line})
        companies[name]["last_line"] = line

    if len(companies) != 2:
        raise ValidationError("The input file must describe exactly two companies.")
    roles = sorted(c["meta"]["role"] for c in companies.values())
    if roles != ["acquirer", "target"]:
        raise ValidationError("One company must have role 'acquirer' and the other 'target'.")

    weights = set()
    for name, company in companies.items():
        meta = company["meta"]
        if meta["shares_outstanding"] <= 0:
            raise ValidationError("%s: shares outstanding must be above zero." % name)
        if meta["net_assets_inr"] <= 0:
            raise ValidationError(
                "%s: net assets are zero or negative, so NAV per share cannot be computed." % name
            )
        if not (MIN_DAYS <= meta["window_days"] <= MAX_WINDOW):
            raise ValidationError(
                "%s: the price window must be between %d and %d trading days."
                % (name, MIN_DAYS, MAX_WINDOW)
            )
        for label in ("weight_market_pct", "weight_nav_pct"):
            if not (0 <= meta[label] <= 100):
                raise ValidationError("Weights must be between 0 and 100 percent.")
        weights.add((meta["weight_market_pct"], meta["weight_nav_pct"]))

        days = company["days"]
        for earlier, later in zip(days, days[1:]):
            if later["date"] == earlier["date"]:
                raise ValidationError(
                    "%s: the date %s appears twice (line %d)."
                    % (name, later["date"].isoformat(), later["line"])
                )
            if later["date"] < earlier["date"]:
                raise ValidationError(
                    "%s: dates are out of order at line %d. List dates from oldest to newest."
                    % (name, later["line"])
                )
        if len(days) < MIN_DAYS:
            raise ValidationError(
                "%s: only %d trading days of prices were given. At least %d are needed."
                % (name, len(days), MIN_DAYS)
            )
        if len(days) < meta["window_days"]:
            raise ValidationError(
                "%s: the window is %d days but only %d days of prices were given."
                % (name, meta["window_days"], len(days))
            )

    if len(weights) != 1:
        raise ValidationError("Both companies must use the same method weights.")
    market, nav = next(iter(weights))
    if abs(market + nav - 100.0) > 1e-9:
        raise ValidationError(
            "The method weights add up to %g%%, but they must add up to 100%%."
            % (market + nav)
        )
    return companies


def vwap(days, window):
    """Task 2: volume-weighted average price over the last `window` trading days."""
    last = days[-window:]
    total_volume = sum(d["volume"] for d in last)
    if total_volume <= 0:
        raise ValidationError("The price window has no traded volume, so VWAP cannot be computed.")
    return sum(d["close"] * d["volume"] for d in last) / total_volume


def nav_per_share(net_assets, shares):
    """Task 2: net assets divided by shares outstanding."""
    return net_assets / shares


def weighted_value(market_value, nav_value, market_pct):
    """Task 3: value per share with the human's weights (percent, 0 to 100)."""
    return market_pct / 100.0 * market_value + (100.0 - market_pct) / 100.0 * nav_value


def swap_ratio(acquirer_value, target_value):
    """Task 3: new acquirer shares for each 1 target share, rounded to 4 places."""
    return round(target_value / acquirer_value, 4)


def sensitivity_table(values):
    """Task 4: swap ratio for market-price weights from 0% to 100% in steps of 10%."""
    rows = []
    for market_pct in range(0, 101, 10):
        acquirer = weighted_value(values["acquirer"]["vwap"], values["acquirer"]["nav"], market_pct)
        target = weighted_value(values["target"]["vwap"], values["target"]["nav"], market_pct)
        rows.append({
            "market_pct": market_pct,
            "nav_pct": 100 - market_pct,
            "ratio": swap_ratio(acquirer, target),
        })
    return rows


def compute(companies, input_path):
    """Tasks 2 to 5: compute all figures, each with its source."""
    values = {}
    for name, company in companies.items():
        meta = company["meta"]
        role_name = meta["role"]
        window = meta["window_days"]
        window_days = company["days"][-window:]
        start = window_days[0]
        end = window_days[-1]
        source = "%s, %s, lines %d to %d" % (
            os.path.basename(input_path), name, start["line"], end["line"]
        )
        vwap_value = vwap(company["days"], window)
        nav_value = nav_per_share(meta["net_assets_inr"], meta["shares_outstanding"])
        values[role_name] = {
            "name": name,
            "window": window,
            "window_start": start["date"],
            "window_end": end["date"],
            "vwap": vwap_value,
            "nav": nav_value,
            "source": source,
            "net_assets": meta["net_assets_inr"],
            "shares": meta["shares_outstanding"],
        }

    market_pct = next(iter(companies.values()))["meta"]["weight_market_pct"]
    acquirer = values["acquirer"]
    target = values["target"]
    acquirer_value = weighted_value(acquirer["vwap"], acquirer["nav"], market_pct)
    target_value = weighted_value(target["vwap"], target["nav"], market_pct)
    ratio = swap_ratio(acquirer_value, target_value)

    warnings = []
    if acquirer["window"] != target["window"]:
        warnings.append(
            "Warning: %s uses a %d-day price window and %s uses a %d-day window. "
            "Compare the two values with care."
            % (acquirer["name"], acquirer["window"], target["name"], target["window"])
        )

    return {
        "values": values,
        "market_pct": market_pct,
        "nav_pct": 100 - market_pct,
        "acquirer_value": acquirer_value,
        "target_value": target_value,
        "ratio": ratio,
        "sensitivity": sensitivity_table(values),
        "warnings": warnings,
    }


def format_report(result, input_path):
    """Task 5: plain-English report, every figure with its source."""
    v = result["values"]
    a, t = v["acquirer"], v["target"]
    lines = [
        "SWAP RATIO DRAFT (made-up data). Not a valuation opinion.",
        "A registered valuer must review and sign before any use.",
        "",
        "Input file: %s" % os.path.basename(input_path),
        "",
    ]
    for label, c in (("Acquirer", a), ("Target", t)):
        lines.append(
            "%s: %s" % (label, c["name"])
        )
        lines.append(
            "  Market value per share (VWAP, %d trading days, %s to %s): %.2f INR. Source: %s."
            % (c["window"], c["window_start"], c["window_end"], c["vwap"], c["source"])
        )
        lines.append(
            "  NAV per share (net assets %.2f INR / %d shares): %.2f INR. Source: %s."
            % (c["net_assets"], c["shares"], c["nav"], c["source"])
        )
    lines += [
        "",
        "Weights used: market price %g%%, NAV %g%% (set in the input file)."
        % (result["market_pct"], result["nav_pct"]),
        "Weighted value per share, %s: %.2f INR. Source: weights and VWAP/NAV above."
        % (a["name"], result["acquirer_value"]),
        "Weighted value per share, %s: %.2f INR. Source: weights and VWAP/NAV above."
        % (t["name"], result["target_value"]),
        "",
        "SWAP RATIO: %.4f new %s share(s) for each 1 %s share. Source: the two weighted values above."
        % (result["ratio"], a["name"], t["name"]),
        "",
        "Sensitivity: swap ratio for each weight split (source: same VWAP and NAV figures).",
        "  Market price %   NAV %   Swap ratio",
    ]
    for row in result["sensitivity"]:
        lines.append(
            "  %14d   %5d   %10.4f" % (row["market_pct"], row["nav_pct"], row["ratio"])
        )
    if result["warnings"]:
        lines.append("")
        lines.extend(result["warnings"])
    return "\n".join(lines) + "\n"


def run(input_path, output_path):
    """Validate, compute and write a new report file. Never touches the input."""
    if os.path.abspath(output_path) == os.path.abspath(input_path):
        raise ValidationError("The output file must not be the input file. Choose a new name.")
    companies = load_companies(input_path)
    result = compute(companies, input_path)
    report = format_report(result, input_path)
    out_dir = os.path.dirname(os.path.abspath(output_path))
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write(report)
    return result


def main(argv):
    if len(argv) != 3:
        print("Usage: python swap_ratio.py <input.csv> <output.txt>")
        return 2
    try:
        result = run(argv[1], argv[2])
    except ValidationError as error:
        print("Stopped: %s" % error)
        print("No ratio was produced.")
        return 1
    print("Swap ratio: %.4f. Report written to %s" % (result["ratio"], argv[2]))
    for warning in result["warnings"]:
        print(warning)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
