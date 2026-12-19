from collections import Counter

import pandas as pd


def clean(records):
    rows = pd.DataFrame(records)
    audit = Counter(initial=len(rows))

    def exclude(reason, mask):
        audit[reason] = int(mask.sum())
        rows.drop(index=rows.index[mask], inplace=True)

    for key in ("issued", "finished"):
        rows[key] = pd.to_datetime(rows[key], errors="coerce")
    exclude("outside_pv_scope", ~rows.solar)
    exclude("missing_identifier", (rows.site < 0) | (rows.permit < 0))
    exclude("invalid_issue", rows.issued.isna())
    rows.sort_values(["issued", "permit"], inplace=True)
    exclude("duplicate_permit", rows.duplicated("permit"))
    exclude("repeat_site", rows.duplicated(["city", "site"]))
    last = rows.city.map({"Saint Paul": "2025-06-30", "Minneapolis": "2026-08-06"})
    exclude("short_follow_up", rows.issued + pd.Timedelta(days=365) > pd.to_datetime(last))
    exclude("no_observed_close", ~rows.closed | rows.finished.isna())
    days = (rows.finished - rows.issued).dt.days
    exclude("invalid_or_over_year", ~days.between(0, 365))
    rows.loc[rows.cost <= 0, "cost"] = None
    audit["kept"] = len(rows)
    days = (rows.finished - rows.issued).dt.days
    q1, q3 = days.quantile([0.25, 0.75])
    audit["flags"] = {"missing_cost": int(rows.cost.isna().sum()), "high_iqr": int((days > q3 + 1.5 * (q3 - q1)).sum())}
    return rows, dict(audit)
