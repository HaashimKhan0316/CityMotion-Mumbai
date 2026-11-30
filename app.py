
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
from traffic import COLUMNS, analyze, summary


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="CityMotion | Urban Mobility",
    page_icon="🚌",
    layout="wide"
)

root = Path(__file__).parent

st.title("CityMotion | Urban Mobility Analytics")

st.caption(
    "Mumbai, Thane and Navi Mumbai • "
    "Transport data explorer and traffic analytics"
)


# ==========================================
# 2. LOAD DATASETS
# ==========================================

try:
    areas = pd.read_csv(
        root / "CityMotion_Final_Area_Data.csv"
    )

    stops = pd.read_csv(
        root / "CityMotion_Cleaned_Bus_Stops.csv"
    )

except (OSError, ValueError) as e:
    st.error(f"Dataset loading error: {e}")
    st.stop()


# ==========================================
# 3. SIDEBAR FILTERS
# ==========================================

st.sidebar.title("🚌 CityMotion")

st.sidebar.caption("Urban Mobility Analytics")

selected = st.sidebar.multiselect(
    "Select project areas",
    areas.Area_Standardized.tolist(),
    default=areas.Area_Standardized.tolist()
)

a = areas[
    areas.Area_Standardized.isin(selected)
].copy()

s = stops[
    stops.Area_ID.isin(a.Area_ID)
].copy()

st.sidebar.divider()

st.sidebar.caption(
    "Study region: Mumbai, Thane and Navi Mumbai"
)

if not selected:
    st.info("Select at least one area.")
    st.stop()


# ==========================================
# 4. CHART AND DOWNLOAD FUNCTIONS
# ==========================================

def chart(fig):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0B1220",
        plot_bgcolor="#172337",
        font_color="#F8FAFC",
        legend_font_color="#F8FAFC",
        title_font_color="#F8FAFC"
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )


def download(label, data, name):

    st.download_button(
        label=label,
        data=data.to_csv(index=False).encode("utf-8"),
        file_name=name,
        mime="text/csv",
        key=name
    )


# ==========================================
# 5. DASHBOARD TABS
# ==========================================

bus, traffic, quality, transit_tab, command_tab, final_tab = st.tabs([
    "Bus stop explorer",
    "Advanced traffic analytics",
    "Data quality",
    "Public Transport Effectiveness",
    "Mobility Command Dashboard",
    "Dataset and Monthly Report"
])


# ==========================================
# 6. BUS STOP EXPLORER
# ==========================================

with bus:

    st.header("Bus Stop Explorer")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Selected areas",
        len(a)
    )

    c2.metric(
        "Candidate records",
        len(s)
    )

    c3.metric(
        "Unique source IDs",
        s.stop_id.nunique()
    )

    c4.metric(
        "Candidate area coverage",
        f"{100 * a.Candidate_Stop_Count.gt(0).mean():.1f}%"
    )

    chart(
        px.bar(
            a.sort_values("Candidate_Stop_Count"),
            x="Candidate_Stop_Count",
            y="Area_Standardized",
            orientation="h",
            title="Candidate matches by area",
            color_discrete_sequence=["#38BDF8"]
        )
    )

    coverage = pd.DataFrame({
        "Status": [
            "Candidates found",
            "No candidates found"
        ],
        "Areas": [
            int(a.Candidate_Stop_Count.gt(0).sum()),
            int(a.Candidate_Stop_Count.eq(0).sum())
        ]
    })

    chart(
        px.pie(
            coverage,
            names="Status",
            values="Areas",
            hole=0.55,
            title="Candidate data coverage"
        )
    )

    st.subheader("Candidate bus stop locations")

    for c in ["stop_lat", "stop_lon"]:
        s[c] = pd.to_numeric(
            s[c],
            errors="coerce"
        )

    geo = s[
        s.stop_lat.between(-90, 90)
        & s.stop_lon.between(-180, 180)
    ]

    if not geo.empty:

        st.map(
            geo,
            latitude="stop_lat",
            longitude="stop_lon"
        )

    else:

        st.info(
            "No candidate coordinates for selection."
        )

    st.subheader("Area summary")

    st.dataframe(
        a,
        width="stretch"
    )

    st.subheader("Bus stop records")

    st.dataframe(
        s[[
            "Area_ID",
            "Project_Area",
            "stop_id",
            "stop_name",
            "stop_lat",
            "stop_lon"
        ]],
        width="stretch"
    )

    download(
        "Download area data",
        a,
        "selected_areas.csv"
    )

    download(
        "Download bus stops",
        s,
        "selected_stops.csv"
    )


# ==========================================
# 7. ADVANCED TRAFFIC ANALYTICS
# ==========================================

with traffic:

    st.header("Advanced Traffic Analytics")

    st.caption(
        "Upload documented observations. "
        "Timestamps must be local IST without timezone offsets. "
        "Use a consistent corridor and direction. "
        "Free-flow time must come from a documented "
        "comparable baseline."
    )

    download(
        "Download blank traffic CSV template",
        pd.DataFrame(columns=COLUMNS),
        "traffic_observations.csv"
    )

    upload = st.file_uploader(
        "Upload traffic observations CSV",
        type="csv"
    )

    path = root / "traffic_observations.csv"

    if upload is None and not path.exists():

        st.info(
            "No traffic observations supplied. "
            "Traffic KPIs and heatmaps are unavailable. "
            "Bus stop counts are not traffic measurements."
        )

    else:

        try:

            raw = pd.read_csv(
                upload if upload is not None else path
            )

            # Demonstration data identification

            simulated = False

            if "source" in raw.columns:

                simulated = (
                    raw["source"]
                    .astype(str)
                    .str.contains(
                        r"SIMULATED|SYNTHETIC|DEMO",
                        case=False,
                        na=False
                    )
                    .any()
                )

            if simulated:

                st.warning(
                    "DEMONSTRATION DATA: This dataset contains "
                    "simulated or demonstration observations. "
                    "These results must not be presented as "
                    "verified real-world traffic measurements."
                )

            else:

                st.info(
                    "Uploaded traffic observations are "
                    "user-supplied and have not been "
                    "independently verified."
                )

            # Existing traffic analysis engine

            d, rejected = analyze(
                raw,
                areas.Area_ID
            )

            st.caption(
                f"Rejected or duplicate rows: {rejected}. "
                "Source labels are user supplied, "
                "not independently verified."
            )

            d = d[
                d.Area_ID.isin(a.Area_ID)
            ].copy()

            if d.empty:

                st.warning(
                    "No valid traffic observations "
                    "for selection."
                )

            else:

                # Traffic KPI cards

                c1, c2, c3, c4 = st.columns(4)

                c1.metric(
                    "Observations",
                    len(d)
                )

                c2.metric(
                    "Mean speed",
                    f"{d.speed_kmh.mean():.1f} km/h"
                )

                c3.metric(
                    "Mean congestion ratio",
                    f"{d.congestion_index.mean():.2f}×"
                )

                c4.metric(
                    "Mean delay",
                    f"{d.delay_min.mean():.1f} min"
                )

                st.caption(
                    "Congestion ratio = observed time / "
                    "free-flow time. Mean speed is the "
                    "arithmetic mean of observation speeds."
                )

                keys = ["Area_ID", "corridor"]

                # Corridor reliability

                score = summary(d, keys)

                st.subheader(
                    "Corridor reliability and variability"
                )

                st.dataframe(
                    score,
                    width="stretch"
                )

                st.caption(
                    "Variability is sample standard deviation "
                    "in minutes; unavailable for one observation. "
                    "Compare like-for-like routes."
                )

                # Hourly congestion

                hourly = summary(
                    d,
                    keys + ["hour"]
                ).sort_values(
                    ["Area_ID", "corridor", "hour"]
                )

                if not hourly.empty:

                    chart(
                        px.line(
                            hourly,
                            x="hour",
                            y="congestion_index",
                            color="corridor",
                            line_group="Area_ID",
                            markers=True,
                            title="Hourly congestion"
                        )
                    )

                # Peak-hour bottlenecks

                st.subheader(
                    "Peak-hour bottlenecks "
                    "(08–11 and 17–21 IST)"
                )

                peak_data = d[d.period.eq("Peak")]

                if not peak_data.empty:

                    peak = summary(
                        peak_data,
                        keys
                    ).sort_values(
                        "congestion_index",
                        ascending=False
                    )

                    st.dataframe(
                        peak,
                        width="stretch"
                    )

                else:

                    st.info(
                        "No peak-hour observations available."
                    )

                # Weekday vs weekend

                st.subheader("Weekday vs weekend")

                week = summary(
                    d,
                    keys + ["day_type"]
                )

                st.dataframe(
                    week,
                    width="stretch"
                )

                if not week.empty:

                    chart(
                        px.bar(
                            week,
                            x="corridor",
                            y="congestion_index",
                            color="day_type",
                            barmode="group",
                            hover_data=["Area_ID"],
                            title="Weekday vs weekend congestion"
                        )
                    )

                # Incident comparison

                st.subheader("Incident comparison")

                incident_data = d[
                    d.incident.isin(["yes", "no"])
                ]

                if not incident_data.empty:

                    incidents = summary(
                        incident_data,
                        keys + [
                            "hour",
                            "day_type",
                            "incident"
                        ]
                    )

                    st.dataframe(
                        incidents,
                        width="stretch"
                    )

                else:

                    st.info(
                        "No classified incident observations."
                    )

                st.caption(
                    "Compare yes/no within matching corridor, "
                    "hour and day type. Descriptive association, "
                    "not causal impact."
                )

                # Geographic congestion visualization

                geo = d[
                    d.latitude.between(-90, 90)
                    & d.longitude.between(-180, 180)
                ]

                if not geo.empty:

                    if simulated:

                        st.subheader(
                            "Simulated congestion locations"
                        )

                    else:

                        st.subheader(
                            "Reported congestion locations "
                            "(historical, not live)"
                        )

                    if hasattr(px, "scatter_map"):

                        chart(
                            px.scatter_map(
                                geo,
                                lat="latitude",
                                lon="longitude",
                                color="congestion_index",
                                hover_name="corridor",
                                color_continuous_scale="Turbo",
                                zoom=9,
                                map_style="carto-darkmatter"
                            )
                        )

                    else:

                        st.map(
                            geo,
                            latitude="latitude",
                            longitude="longitude"
                        )

                        st.caption(
                            "Fallback map shows locations only."
                        )

                else:

                    st.info(
                        "No valid geographic coordinates."
                    )

                # Source records

                st.subheader("Source records")

                st.dataframe(
                    d,
                    width="stretch"
                )

                # Export analyzed results

                export_data = d.copy()
                export_score = score.copy()

                data_status = (
                    "Contains demonstration data"
                    if simulated
                    else "User-supplied; not independently verified"
                )

                export_data["Data_Status"] = data_status
                export_score["Data_Status"] = data_status

                download(
                    "Download analyzed traffic",
                    export_data,
                    "traffic_analyzed.csv"
                )

                download(
                    "Download corridor scorecards",
                    export_score,
                    "corridor_scorecards.csv"
                )

        except (
            ValueError,
            TypeError,
            AttributeError,
            KeyError,
            OSError
        ) as e:

            st.error(
                f"Check CSV format or analytics configuration: {e}"
            )


# ==========================================
# 8. DATA QUALITY
# ==========================================

with quality:

    st.header("Data Quality and Limitations")

    st.warning(
        "Vehicle counts are unverified baseline values, "
        "not measured traffic."
    )

    st.info(
        "Bus stops are text-matched candidates, "
        "not verified area boundaries."
    )

    missing = a.loc[
        a.Candidate_Stop_Count.eq(0),
        "Area_Standardized"
    ].tolist()

    if missing:

        st.warning(
            "Further bus stop research required: "
            + ", ".join(missing)
        )

    st.dataframe(
        a,
        width="stretch"
    )


# ==========================================
# 9. FOOTER
# ==========================================

st.divider()

st.caption(
    "CityMotion | Urban Mobility Analytics | Internship Project"
)
from transit import show_transit

with transit_tab:
    show_transit(root)

from mobility import show_mobility
from finalize import show_final

with command_tab:
    show_mobility(root, areas, selected)

with final_tab:
    show_final(root)
