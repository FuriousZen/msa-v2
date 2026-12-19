import re
from pathlib import Path

import pandas as pd
from solar.companies import CHOICES, COMPANIES


def day(series):
    return pd.to_datetime(series, unit="ms", errors="coerce").dt.date


def prepare(city, frame, columns):
    rows = frame[columns.split()].copy()
    rows.columns = ["permit", "address", "issued", "finished", "cost", "kind", "status", "scope"]
    rows["city"] = city
    mn = city == "Minneapolis"
    scope = frame["comments" if mn else "FOLDERDESCRIPTION"].fillna("").str.lower()
    angle = scope.str.extract(r"(\d{1,2}(?:\.\d+)?)\s*(?:degrees?|°)\s*tilt", expand=False)
    after = scope.str.extract(r"\btilt(?: angle)?(?: of)?[: ]+(\d{1,2}(?:\.\d+)?)\s*(?:degrees?|°)", expand=False)
    tilt = pd.to_numeric(angle.fillna(after))
    rows["tilt"] = tilt.where(tilt.between(0, 90))
    rows["mount"] = "Unknown"
    roof = scope.str.contains(r"\broof(?:top)?\b")
    ground = scope.str.contains(r"ground[- ]mount")
    rows.loc[roof & ~ground, "mount"] = "Roof"
    rows.loc[ground & ~roof, "mount"] = "Ground"
    work = frame["workType" if mn else "WORK_TYPE"].fillna("").str.lower()
    rows["work_type"] = "Other"
    rows.loc[work.str.contains("remodel|repair|alter"), "work_type"] = "Alteration"
    rows.loc[work.str.contains("new"), "work_type"] = "New"
    rows.loc[work.eq("addition"), "work_type"] = "Addition"
    rows["permit_type"] = "Building" if mn else frame.FOLDER_TYPE.str.replace(" Permit", "", regex=False)
    names = frame["applicantName" if city == "Minneapolis" else "CONTRACTORNAME"].fillna("").str.casefold()
    rows["installer"] = names.map(lambda v: next((c for c in COMPANIES if c.casefold() in v), CHOICES[0]))
    rows["issued"] = day(rows.issued)
    rows["finished"] = day(rows.finished)
    address = rows.pop("address").str.upper().str.replace(r"[^A-Z0-9]", "", regex=True)
    rows["site"] = pd.factorize(address.replace("", None))[0]
    if city == "Minneapolis":
        rows["residential"] = rows.kind.eq("Res")
        rows["solar"] = rows.scope.str.contains(r"photovolta|solar.{0,40}(?:pv|panel|array|electric|energy system)|pv system", flags=re.I, na=False)
        rows["closed"] = rows.status.eq("Closed")
    else:
        rows["residential"] = rows.kind.str.startswith("Residential", na=False)
        rows["solar"] = rows.scope.eq("Solar PV Systems") & frame.FOLDER_TYPE.eq("Electrical Permit")
        rows["closed"] = rows.status.eq("Finaled")
    return rows.drop(columns=["kind", "status", "scope"])


if __name__ == "__main__":
    m = prepare("Minneapolis", pd.read_json("data/archived.json"), "permitNumber Display issueDate completeDate permit_Value permitType status comments")
    s = prepare("Saint Paul", pd.read_json("data/s.json"), "PERMITNUMBER ADDRESS ISSUEDATE FINALDATE EST_VALUE_OF_WORK WORK_TYPE STATUS SUB_TYPE")
    combined = pd.concat([m, s], ignore_index=True)
    combined["permit"] = pd.factorize(combined.city + ":" + combined.permit)[0]
    combined.to_csv(Path("data/snapshot.csv"), index=False)
