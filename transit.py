
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px

COLUMNS = [
    "Area_ID", "route_id", "segment",
    "scheduled_time", "actual_time",
    "passengers", "capacity",
    "scheduled_trips", "operated_trips",
    "source"
]

def show_transit(root):

    st.header("Public Transport Effectiveness")

    st.caption(
        "Route punctuality, passenger load, "
        "service performance and optimization."
    )

    st.download_button(
        "Download transit CSV template",
        pd.DataFrame(columns=COLUMNS).to_csv(index=False),
        "transit_template.csv",
        "text/csv"
    )

    upload = st.file_uploader(
        "Upload transit dataset",
        type="csv",
        key="transit_upload"
    )

    path = Path(root) / "transit_observations.csv"

    if upload is None and not path.exists():
        st.info("Transit observations are required.")
        return

    df = pd.read_csv(
        upload if upload is not None else path
    )

    missing = set(COLUMNS) - set(df.columns)

    if missing:
        st.error(f"Missing columns: {missing}")
        return

    df = df[COLUMNS].drop_duplicates().copy()

    for c in [
        "passengers", "capacity",
        "scheduled_trips", "operated_trips"
    ]:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    df["scheduled_time"] = pd.to_datetime(
        df["scheduled_time"], errors="coerce"
    )

    df["actual_time"] = pd.to_datetime(
        df["actual_time"], errors="coerce"
    )

    df = df.dropna()

    df = df[
        (df["capacity"] > 0) &
        (df["passengers"] >= 0) &
        (df["scheduled_trips"] > 0) &
        (df["operated_trips"] >= 0)
    ].copy()

    if df.empty:
        st.warning("No valid transit records.")
        return

    st.warning(
        "Source labels are not independently verified. "
        "Simulated records are demonstration data only."
    )

    df["delay_min"] = (
        df["actual_time"] - df["scheduled_time"]
    ).dt.total_seconds() / 60

    df["on_time"] = df["delay_min"].between(-1, 5)

    df["load_pct"] = (
        df["passengers"] / df["capacity"] * 100
    )

    df["service_pct"] = (
        df["operated_trips"] /
        df["scheduled_trips"] * 100
    )

    score = df.groupby(
        ["Area_ID", "route_id", "segment"]
    ).agg(
        punctuality=("on_time", "mean"),
        avg_delay=("delay_min", "mean"),
        avg_load=("load_pct", "mean"),
        scheduled=("scheduled_trips", "sum"),
        operated=("operated_trips", "sum")
    ).reset_index()

    score["punctuality"] *= 100

    score["service_pct"] = (
        score["operated"] /
        score["scheduled"] * 100
    )

    overloaded = score[score["avg_load"] > 100]
    low_service = score[score["service_pct"] < 80]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Punctuality",
        f"{df['on_time'].mean()*100:.1f}%"
    )

    c2.metric(
        "Average load",
        f"{df['load_pct'].mean():.1f}%"
    )

    c3.metric("Overloaded segments", len(overloaded))
    c4.metric("Low-service segments", len(low_service))

    st.caption(
        "Prototype thresholds: on-time = 1 minute early "
        "to 5 minutes late; overload = above 100%; "
        "low service = below 80% of scheduled trips."
    )

    st.subheader("Route punctuality")

    st.plotly_chart(px.bar(
        score,
        x="route_id",
        y="punctuality",
        color="segment",
        barmode="group",
        template="plotly_dark"
    ))

    st.subheader("Passenger load distribution")

    st.plotly_chart(px.box(
        df,
        x="route_id",
        y="load_pct",
        color="route_id",
        template="plotly_dark"
    ))

    st.subheader("Overloaded route segments")
    st.dataframe(overloaded)

    st.subheader("Low-service route segments")
    st.dataframe(low_service)

    st.subheader("Route optimization recommendations")

    for _, row in score.iterrows():

        label = f"{row['route_id']} - {row['segment']}"

        if row["avg_load"] > 100:
            st.warning(
                f"{label}: Review additional vehicle capacity."
            )

        if row["service_pct"] < 80:
            st.warning(
                f"{label}: Investigate missed scheduled trips."
            )

        if row["punctuality"] < 80:
            st.info(
                f"{label}: Review timetable and delay causes."
            )

    st.subheader("Transit performance scorecard")
    st.dataframe(score.round(2))

    st.download_button(
        "Download transit scorecard",
        score.to_csv(index=False),
        "transit_scorecard.csv",
        "text/csv"
    )
