"""Read agent accounts from an Okta or Microsoft Entra user export, as `import agents FILE --from okta|entra`.

Identity providers already list your service and bot accounts; these presets map their CSV columns onto the agents
import so nothing is retyped:

| field          | Okta export columns                 | Entra export columns                          |
|----------------|-------------------------------------|-----------------------------------------------|
| agent_id       | login, Username                     | userPrincipalName, appId, Application ID      |
| role           | title, Title (else the display name)| jobTitle (else displayName, Name)             |
| manager        | manager, managerEmail               | manager, managerUserPrincipalName             |
| cost_center    | costCenter, department              | costCenter, department                        |
| start          | created, Created                    | createdDateTime, Created on                   |
| disabled rows  | status DEPROVISIONED or SUSPENDED   | accountEnabled False                          |

Headers are matched without regard to case, spaces or punctuation. Disabled accounts are left out and counted.
An export rarely carries a manager or a budget, so `--manager` and `--monthly-budget` fill any gap, and
`--match bot` keeps only accounts whose id or name contains that text (user exports include people too).
"""

from __future__ import annotations

import csv
import re

SOURCES = ("okta", "entra")
FIELDS = {
    "okta": {
        "agent_id": ("login", "username", "profilelogin"),
        "role": ("title", "profiletitle"),
        "name": ("displayname", "firstname"),
        "manager": ("manager", "manageremail", "profilemanager"),
        "cost_center": ("costcenter", "profilecostcenter", "department", "profiledepartment"),
        "start": ("created", "activated"),
        "status": ("status",),
    },
    "entra": {
        "agent_id": ("userprincipalname", "appid", "applicationid", "applicationclientid"),
        "role": ("jobtitle",),
        "name": ("displayname", "name"),
        "manager": ("manager", "manageruserprincipalname", "managermail"),
        "cost_center": ("costcenter", "employeeorgdatacostcenter", "department"),
        "start": ("createddatetime", "createdon", "created"),
        "status": ("accountenabled", "enabled"),
    },
}
DISABLED = {"okta": {"deprovisioned", "suspended"}, "entra": {"false", "no", "0"}}


def _norm(h: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (h or "").lower())


def _pick(row: dict, names) -> str:
    for n in names:
        if row.get(n):
            return row[n]
    return ""


def read_export(path: str, source: str, manager: str = "", budget: str = "", match: str = "") -> tuple[list, int]:
    """(rows in the agents import shape with their file line numbers, number of disabled accounts left out)."""
    if source not in SOURCES:
        raise ValueError(f"--from must be one of {SOURCES}")
    f = FIELDS[source]
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        header = [_norm(h) for h in reader.fieldnames or []]
        if not any(h in header for h in f["agent_id"]):
            raise ValueError(
                f"{path}: this does not look like an {source} export (no {' / '.join(f['agent_id'])} column)"
            )
        out, disabled = [], 0
        for n, raw in enumerate(reader, 2):
            row = {h: (v or "").strip() for h, v in zip(header, raw.values())}
            aid = _pick(row, f["agent_id"])
            if not aid:
                continue
            if _pick(row, f["status"]).lower() in DISABLED[source]:
                disabled += 1
                continue
            name = _pick(row, f["name"])
            if match and match.lower() not in f"{aid} {name}".lower():
                continue
            out.append(
                (
                    n,
                    {
                        "agent_id": aid,
                        "role": _pick(row, f["role"]) or name or "agent",
                        "manager": _pick(row, f["manager"]) or manager,
                        "cost_center": _pick(row, f["cost_center"]),
                        "monthly_budget": budget,
                        "start": _pick(row, f["start"])[:10],
                    },
                )
            )
    if not out:
        raise ValueError(f"{path}: no active accounts" + (f" matching {match!r}" if match else ""))
    return out, disabled
