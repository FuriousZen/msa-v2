import os

import django
import numpy as np
import pandas as pd
import streamlit as st

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.db import close_old_connections, connection
from solar.repository import dataset
from solar.models import Release, Snapshot

st.set_page_config(page_title="Midwest Solar | Analytics", layout="wide")
close_old_connections()
kind = Snapshot.objects.values_list("kind", flat=True).first() or "empty"
if kind == "private":
    from django.contrib.auth import authenticate
    if not st.session_state.get("staff"):
        with st.form("sign-in"):
            username = st.text_input("Staff username")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Sign in"):
                user = authenticate(username=username, password=password)
                if user and user.is_staff:
                    st.session_state.staff = True
                    st.rerun()
                st.error("Staff login required.")
        st.stop()
    if st.button("Sign out"):
        st.session_state.clear()
        st.rerun()
st.caption("MIDWEST SOLAR ANALYTICS   /   " + kind.upper())
st.title("Solar project analysis")
release = Release.objects.defer("artifact").filter(active=True).first()
if not release:
    st.info("Import projects and run training to view results.")
    st.stop()
r = release.report
if kind == "synthetic":
    st.warning("Simulation only. These scores measure recovery of assumed rules, not real project performance.")
elif kind == "public":
    st.warning("Public records measure administrative closure. Do not use these estimates for scheduling.")
st.caption(f"Benchmark model: {r['winner']}. Evaluation describes the original time split. Refit accuracy is unmeasured.")
try:
    frame, digest = dataset()
except ValueError as exc:
    st.warning(str(exc))
    st.stop()
a, b, c, d = st.columns(4)
a.metric("Active records", len(frame))
b.metric("Model version", f"v{release.pk}")
c.metric("Original holdout R²", f'{r["holdout"]["r2"]:.3f}')
d.metric("Original mean absolute error", f'{r["holdout"]["mae"]:.1f} days')
if release.fingerprint != digest:
    st.info("The active project list differs from the fitted data.")
section = st.radio("Explore", ["Dataset", "Model comparison", "Tuning", "Errors", "SHAP"], horizontal=True)
if section == "Dataset":
    city = st.selectbox("City", [None, *sorted(frame.city.unique())], format_func=lambda value: value or "All cities")
    subset = frame if city is None else frame[frame.city == city]
    st.subheader("Days to permit closure")
    st.bar_chart(subset.groupby((subset.days // 15) * 15).size().rename("Projects"), x_label="Start of 15-day bin")
    st.dataframe(subset.groupby("city").days.describe())
    st.subheader("Feature coverage")
    st.dataframe(subset[["cost", "size_kw", "tilt", "mount", "work_type", "permit_type"]].replace("Unknown", np.nan).count().rename("Known rows"))
    st.subheader("Cleaning audit · original import")
    st.json(Snapshot.objects.get().audit)
elif section == "Model comparison":
    st.subheader("Five expanding validation windows")
    st.dataframe(pd.DataFrame(r["cv"]).T.drop(columns=["params", "folds", "trial"], errors="ignore").astype(float).sort_values("r2", ascending=False))
    name = st.selectbox("Inspect model", list(r["cv"]), index=list(r["cv"]).index(r["winner"]))
    st.dataframe(pd.DataFrame(r["cv"][name]["folds"]))
    st.json(r["cv"][name].get("params", {}))
elif section == "Tuning":
    st.subheader("MLflow validation runs")
    with connection.cursor() as cur:
        cur.execute("""
            SELECT f.value, t.value, m.value, jsonb_object_agg(p.key,p.value)
            FROM tracking.metrics m JOIN tracking.tags f USING(run_uuid)
            JOIN tracking.tags t USING(run_uuid) JOIN tracking.tags s USING(run_uuid)
            JOIN tracking.params p USING(run_uuid)
            WHERE m.key='r2' AND f.key='family' AND t.key='trial' AND s.key='snapshot'
              AND s.value=%s AND t.value <> 'reference'
            GROUP BY f.value,t.value,m.value
        """, [r["benchmark_digest"]])
        trials = [(k, int(i), v, props) for k,i,v,props in cur.fetchall()]
    import json
    family = st.selectbox("Algorithm", ["XGBoost", "Forest", "Boosting", "Ridge"])
    rows = [{"trial": i, "r2": v, **(json.loads(p) if isinstance(p, str) else p)} for k,i,v,p in trials if k == family]
    if rows:
        df = pd.DataFrame(rows).astype(float).sort_values("trial").set_index("trial")
        st.line_chart(df.r2.cummax(), y_label="Best R² so far")
        param = st.selectbox("Parameter", list(df.columns[1:]))
        st.scatter_chart(df, x=param, y="r2")
        st.dataframe(df.sort_values("r2", ascending=False))
    else:
        st.info("No trials available.")
elif section == "Errors":
    st.subheader("Predicted versus recorded days")
    data = pd.DataFrame(r["predictions"])
    st.scatter_chart(data, x="days", y="estimate", color="city")
    st.subheader("Prediction minus recorded duration")
    st.bar_chart(((data.estimate-data.days)//10*10).value_counts().sort_index(), x_label="Residual bin (days)")
    st.dataframe(pd.DataFrame(r["cities"]).T)
    st.subheader("Holdout benchmarks")
    st.dataframe(pd.DataFrame(r["references"]).T)
else:
    st.subheader("Average absolute SHAP contribution in days")
    st.bar_chart(pd.Series(r["importance"]).sort_values(ascending=False).head(12), horizontal=True)
    st.caption("These are associations. A one-hot installer indicator also contributes when the installer is absent.")
    st.caption("Use an estimate in Django to see local adjustments for one project.")
close_old_connections()
