
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
from traffic import analyze, summary


def show_mobility(root, areas, selected):

    root = Path(root)

    st.header("Mobility Command Dashboard")

    st.caption(
        "Integrated urban mobility and "
        "infrastructure planning analytics"
    )

    a = areas[
        areas.Area_Standardized.isin(selected)
    ].copy()

    path = root / "traffic_observations.csv"

    if not path.exists():
        st.warning("Traffic dataset unavailable.")
        return

    try:
        raw = pd.read_csv(path)
        d, rejected = analyze(raw, areas.Area_ID)

        d = d[d.Area_ID.isin(a.Area_ID)].copy()

        if d.empty:
            st.warning("No valid observations.")
            return

        st.warning(
            "Planning prototype: results may contain "
            "simulated observations. Not verified "
            "real-world traffic measurements."
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Study Areas", len(a))
        c2.metric("Traffic Observations", len(d))

        c3.metric(
            "Average Speed",
            f"{d.speed_kmh.mean():.1f} km/h"
        )

        c4.metric(
            "Congestion Ratio",
            f"{d.congestion_index.mean():.2f}x"
        )

        score = summary(
            d, ["Area_ID", "corridor"]
        )

        score = score.merge(
            a[["Area_ID", "Area_Standardized"]],
            on="Area_ID",
            how="left"
        )

        score = score.sort_values(
            "congestion_index",
            ascending=False
        )

        def priority(value):
            if value >= 2:
                return "Critical"
            elif value >= 1.5:
                return "High"
            elif value >= 1.2:
                return "Moderate"
            return "Low"

        score["Priority"] = (
            score["congestion_index"].apply(priority)
        )

        st.caption(
            "Priority levels are prototype thresholds, "
            "not official traffic engineering standards."
        )

        st.subheader("Traffic Bottleneck Ranking")

        st.dataframe(score, width="stretch")

        st.subheader("Area-wise Congestion")

        area_score = (
            d.groupby("Area_ID", as_index=False)
            ["congestion_index"].mean()
        )

        area_score = area_score.merge(
            a[["Area_ID", "Area_Standardized"]],
            on="Area_ID"
        )

        fig = px.bar(
            area_score.sort_values("congestion_index"),
            x="congestion_index",
            y="Area_Standardized",
            orientation="h",
            color="congestion_index",
            color_continuous_scale="RdYlGn_r",
            template="plotly_dark"
        )

        st.plotly_chart(fig, width="stretch")

        st.subheader("Hourly Congestion Heatmap")

        heat = d.merge(
            a[["Area_ID", "Area_Standardized"]],
            on="Area_ID",
            how="left"
        )

        matrix = heat.pivot_table(
            index="Area_Standardized",
            columns="hour",
            values="congestion_index",
            aggfunc="mean"
        )

        fig = px.imshow(
            matrix,
            aspect="auto",
            color_continuous_scale="RdYlGn_r",
            template="plotly_dark",
            labels={
                "x": "Hour (IST)",
                "y": "Area",
                "color": "Congestion Ratio"
            }
        )

        st.plotly_chart(fig, width="stretch")

        st.subheader("Geographic Congestion Map")

        geo = d[
            d.latitude.between(-90, 90)
            & d.longitude.between(-180, 180)
        ]

        if not geo.empty:

            if hasattr(px, "scatter_map"):

                fig = px.scatter_map(
                    geo,
                    lat="latitude",
                    lon="longitude",
                    color="congestion_index",
                    hover_name="corridor",
                    color_continuous_scale="RdYlGn_r",
                    map_style="carto-darkmatter",
                    zoom=9
                )

                fig.update_layout(
                    template="plotly_dark"
                )

                st.plotly_chart(fig, width="stretch")

            else:
                st.map(
                    geo,
                    latitude="latitude",
                    longitude="longitude"
                )

                st.caption("Location-only fallback map.")

        st.subheader("Infrastructure Planning Recommendations")

        recommendations = {
            "Critical": (
                "Prioritize field surveys, junction "
                "capacity and signal timing studies."
            ),
            "High": (
                "Evaluate signal coordination and "
                "public transport priority."
            ),
            "Moderate": (
                "Monitor peak-hour demand and "
                "evaluate service frequency."
            ),
            "Low": (
                "Continue monitoring and routine "
                "transport planning."
            )
        }

        score["Recommendation"] = (
            score["Priority"].map(recommendations)
        )

        score["Data_Status"] = (
            "Prototype - not independently verified"
        )

        st.dataframe(
            score[[
                "Area_Standardized",
                "corridor",
                "congestion_index",
                "Priority",
                "Recommendation",
                "Data_Status"
            ]],
            width="stretch"
        )

        st.caption(
            "Recommendations are preliminary and "
            "require verified field data before implementation."
        )

        st.download_button(
            "Download Mobility Planning Summary",
            score.to_csv(index=False).encode("utf-8"),
            "mobility_planning_summary.csv",
            "text/csv"
        )

    except (ValueError, KeyError, TypeError,
            AttributeError, OSError) as e:

        st.error(f"Mobility analytics error: {e}")
