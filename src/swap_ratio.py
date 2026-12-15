"""Weighting, swap ratio and consistency checks."""


def weighted_value(values, weights):
    if abs(sum(weights.values()) - 1) > 1e-9:
        raise ValueError(f"Weights must add up to 1, got {sum(weights.values())}")
    return sum(values[m][0] * w for m, w in weights.items())


def swap_ratio(value_a, value_b):
    """Shares of A to issue for each share of B."""
    return value_b / value_a


def consistency_checks(a, b):
    issues = []
    for key in ["valuation_date", "currency", "terminal_growth"]:
        if a[key] != b[key]:
            issues.append(f"{key} differs: {a['name']} = {a[key]}, {b['name']} = {b[key]}")
    if abs(a["wacc"] - b["wacc"]) > 0.03:
        issues.append(f"WACC gap above 3 points ({a['wacc']:.1%} vs {b['wacc']:.1%}): justify the risk difference")
    for c in (a, b):
        if len(c["fcf_forecast"]) != len(a["fcf_forecast"]):
            issues.append("Forecast periods differ between the two companies")
            break
        if c["wacc"] <= c["terminal_growth"]:
            issues.append(f"{c['name']}: WACC must be above terminal growth")
    return issues
