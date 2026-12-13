"""Reporting helpers for the analytics side."""


def parse_csv(text):
    """Parse CSV text into a list of row dicts, keyed by the header row.

    Used by monthly_report() below.
    """
    lines = text.strip().split("\n")
    header = lines[0].split(",")
    rows = []
    for line in lines[1:]:
        cells = line.split(",")
        row = {}
        for i, key in enumerate(header):
            row[key] = cells[i] if i < len(cells) else ""
        rows.append(row)
    return rows


def deep_copy_config(cfg):
    """Recursively copy a nested dict/list config so callers can mutate safely."""
    if isinstance(cfg, dict):
        return {k: deep_copy_config(v) for k, v in cfg.items()}
    if isinstance(cfg, list):
        return [deep_copy_config(v) for v in cfg]
    return cfg


def monthly_report(csv_text):
    """Turn an exported CSV of transactions into a per-category total."""
    rows = parse_csv(csv_text)
    totals = {}
    for row in rows:
        cat = row.get("category", "uncategorized")
        amount = float(row.get("amount", "0") or "0")
        totals[cat] = totals.get(cat, 0.0) + amount
    return totals
