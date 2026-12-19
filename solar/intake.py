import hashlib
import io
import json
from datetime import date
from zipfile import ZipFile

import pandas as pd
from django.db import transaction

from solar.inputs import OPTIONAL, prepare
from solar.models import Installation, Snapshot
from solar.repository import lock_edits

FIELDS = ["project_id", "issued", "finished", *OPTIONAL]
ALIASES = {"tilt_angle": "tilt", "tilt_degrees": "tilt", "permit_issue_date": "issued", "completion_date": "finished", "system_size_kw": "size_kw",
           "project_cost": "cost", "property_type": "residential", "installation_type": "mount",
           "battery_storage": "battery", "municipality": "city", "contractor": "installer"}


def read_sheet(name, contents):
    if len(contents) > 5_000_000:
        raise ValueError("Maximum upload size is 5 MB.")
    data = io.BytesIO(contents)
    try:
        if name.lower().endswith(".xlsx"):
            with ZipFile(data) as book:
                if sum(item.file_size for item in book.infolist()) > 25000000:
                    raise ValueError
            frame = pd.read_excel(data, engine="openpyxl", dtype=str, nrows=25001, keep_default_na=False)
        elif name.lower().endswith(".csv"):
            if b"\x00" in contents:
                raise ValueError
            frame = pd.read_csv(data, dtype=str, nrows=25001, keep_default_na=False)
        else:
            raise ValueError
    except Exception as exc:
        raise ValueError("Choose a readable UTF-8 CSV or a single-table XLSX workbook.") from exc
    if not isinstance(frame.index, pd.RangeIndex):
        raise ValueError("Check the number of CSV columns against the header.")
    if frame.empty or len(frame) > 25000:
        raise ValueError("Supply between 1 and 25,000 rows.")
    frame.columns = frame.columns.str.strip().str.lower().str.replace(" ", "_")
    frame = frame.rename(columns=ALIASES)
    if frame.columns.duplicated().any() or set(frame) - set(FIELDS) or not set(FIELDS[:3]) <= set(frame):
        raise ValueError("Use the template headings once each. Required fields are project_id, issued and finished.")
    if frame.apply(lambda col: col.str.contains(chr(0), regex=False, na=False)).any().any():
        raise ValueError("Invalid text in file.")
    frame = frame.apply(lambda col: col.str.strip()).replace("", None)
    for col, limit in (("project_id",100), ("city",80), ("installer",100), ("mount",40), ("permit_type",40), ("work_type",40)):
        if col in frame and frame[col].fillna("").str.len().gt(limit).any():
            raise ValueError(f"{col} must contain at most {limit} characters.")
    if frame.project_id.isna().any():
        raise ValueError("Each row needs a project ID.")
    for col in ("issued", "finished"):
        frame[col] = pd.to_datetime(frame[col].str.removesuffix(" 00:00:00"), format="%Y-%m-%d", errors="coerce")
        if frame[col].isna().any():
            raise ValueError(f"Invalid {col}. Use completed records with YYYY-MM-DD dates.")
    if (frame.finished > pd.Timestamp(date.today())).any() or (frame.finished < frame.issued).any():
        raise ValueError("Completion must be on or after issue and no later than today.")
    if (frame.issued > pd.Timestamp(date.today()) - pd.Timedelta(days=365)).any() or (frame.issued.dt.year < 1900).any():
        raise ValueError("Use issue dates since 1900 with at least 365 days of follow-up.")
    for col in ("residential", "battery"):
        if col in frame:
            values = {"true": True, "false": False, "yes": True, "no": False, "1": True, "0": False}
            if col == "residential":
                values.update({"residential": True, "commercial": False, "non-residential": False})
            parsed = frame[col].str.lower().map(values)
            if (parsed.isna() & frame[col].notna()).any():
                raise ValueError(f"Invalid {col}. Use yes or no.")
            frame[col] = parsed
    for col in ("cost", "size_kw", "tilt"):
        if col in frame:
            try:
                frame[col] = pd.to_numeric(frame[col])
            except ValueError as exc:
                raise ValueError(f"Enter numeric {col} without currency symbols or units.") from exc
    initial = len(frame)
    frame = frame.drop_duplicates()
    if frame.project_id.duplicated().any():
        raise ValueError("Conflicting duplicate project IDs. Correct them before importing.")
    return prepare(frame), initial


@transaction.atomic
def store_frame(frame, kind, initial):
    lock_edits()
    frame = prepare(frame)
    records = json.loads(frame[FIELDS].to_json(orient="records", date_format="iso"))
    digest = hashlib.sha256(json.dumps(records, sort_keys=True).encode()).hexdigest()
    if Snapshot.objects.filter(pk=digest, kind=kind).exists():
        return Snapshot.objects.get(pk=digest)
    if Snapshot.objects.exists() or Installation.objects.exists():
        raise ValueError("Choose an empty workspace. Datasets cannot be mixed.")
    audit = {"initial": initial, "duplicates_removed": initial-len(records), "kept": len(records),
             "missing": {key: int(frame[key].isna().sum()) for key in OPTIONAL}}
    snapshot = Snapshot.objects.create(digest=digest, records=records, audit=audit, kind=kind)
    entries = []
    for record in records:
        row = {**record, "issued": record["issued"][:10], "finished": record["finished"][:10]}
        for k, default in OPTIONAL.items():
            if row[k] is None:
                row[k] = default
        entries.append(Installation(**row))
    Installation.objects.bulk_create(entries)
    return snapshot
