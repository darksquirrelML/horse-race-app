#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# -------------------------
# Page config
# -------------------------
st.set_page_config(page_title="Horse Race Dashboard", page_icon="🏇", layout="wide")

# -------------------------
# Load data
# -------------------------
@st.cache_data
def load_data():
    hist = pd.read_csv("horse_race_data.csv", dtype=str)
    daily = pd.read_csv("horse_result.csv", dtype=str)

    # HISTORICAL
    if "RaceDate" in hist.columns:
        hist["RaceDate"] = pd.to_datetime(hist["RaceDate"], errors="coerce", dayfirst=True)
    else:
        hist["RaceDate"] = pd.NaT
    hist["Placing"] = pd.to_numeric(hist.get("Placing", pd.NA), errors="coerce")
    hist = hist.rename(columns={"HorseName": "Horse"})
    hist["Jockey"] = hist.get("Jockey", None)

    # DAILY
    daily = daily.rename(columns={"HorseName": "Horse"})
    daily["Jockey"] = daily.get("Jockey", None)
    daily["P_top3"] = pd.to_numeric(daily.get("1", daily.get("P_top3", pd.NA)), errors="coerce")
    daily["P_not_top3"] = pd.to_numeric(daily.get("0", daily.get("P_not_top3", pd.NA)), errors="coerce")
    daily["PredictedTop3"] = pd.to_numeric(daily.get("Top3_Prediction", daily.get("PredictedTop3", pd.NA)), errors="coerce")

    return hist, daily

hist_df, daily_df = load_data()

# -------------------------
# Tabs
# -------------------------
tab_today, tab_history = st.tabs(["📅 Today's Race", "📚 Historical Analysis"])

# -------------------------
# Sidebar filters for Tab 1 — Today's Race
# -------------------------
st.sidebar.header("📌 Today's Race Filters")
race_numbers = sorted(daily_df["RaceNumber"].dropna().unique().tolist())
selected_race = st.sidebar.selectbox("Select Race Number:", race_numbers)

# -------------------------
# Sidebar filters for Tab 2 — Historical Analysis
# -------------------------
st.sidebar.header("📚 Historical Analysis Filters")
sel_horse = st.sidebar.selectbox("Horse", ["All"] + sorted(hist_df["Horse"].dropna().unique()))
sel_jockey = st.sidebar.selectbox("Jockey", ["All"] + sorted(hist_df["Jockey"].dropna().unique()))
sel_track = st.sidebar.selectbox("Track", ["All"] + sorted(hist_df["Track"].dropna().unique()))
sel_distance = st.sidebar.selectbox("Distance", ["All"] + sorted(hist_df["Distance"].dropna().unique()))
sel_class = st.sidebar.selectbox("Class", ["All"] + sorted(hist_df["Class"].dropna().unique()))

# =========================
# TAB 1 — Today’s Race
# =========================
with tab_today:
    st.header("📅 Today's Race — Predictions & Top 3 Grid")

    # Filter daily race by selected race number
    daily_race_df = daily_df[daily_df["RaceNumber"] == selected_race].copy()
    if daily_race_df.empty:
        st.warning("No records found for the selected race.")
    else:
        # Automatically determine Track/Class/Distance for this race
        selected_track = daily_race_df["Track"].iloc[0] if "Track" in daily_race_df.columns else None
        selected_class = daily_race_df["Class"].iloc[0] if "Class" in daily_race_df.columns else None
        selected_distance = daily_race_df["Distance"].iloc[0] if "Distance" in daily_race_df.columns else None

        st.markdown(f"**Track:** {selected_track} | **Class:** {selected_class} | **Distance:** {selected_distance}")

        # --- KPI Cards ---
        st.subheader("Key Metrics — Today")
        total_horses = daily_race_df["Horse"].nunique()
        prob_col = "P_top3" if "P_top3" in daily_race_df.columns else "PredictedTop3"
        avg_probs = daily_race_df.groupby("Horse")[prob_col].mean().reset_index(name="avg_prob")
        top_prob_row = avg_probs.sort_values("avg_prob", ascending=False).iloc[0]
        highest_prob_text = f"{top_prob_row['Horse']} ({top_prob_row['avg_prob']:.2f})"
        avg_top3_prob = avg_probs["avg_prob"].mean()
        top_jockey_row = daily_race_df.groupby("Jockey")[prob_col].mean().reset_index(name="avg_prob").sort_values("avg_prob", ascending=False).iloc[0]
        top_jockey_text = f"{top_jockey_row['Jockey']} ({top_jockey_row['avg_prob']:.2f})"

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Horses Today", total_horses)
        c2.metric("Highest Prob Horse", highest_prob_text)
        c3.metric("Top Jockey (avg prob)", top_jockey_text)
        c4.metric("Avg Top3 Prob (horse avg)", f"{avg_top3_prob:.2f}")

        st.markdown("---")

        # --- CSV Download ---
#         csv = daily_race_df.to_csv(index=False)
#         st.download_button(
#             label="📥 Download Filtered Race CSV",
#             data=csv,
#             file_name=f"race_{selected_race}.csv",
#             mime="text/csv"
#         )
#######################################################################################################################
        # --- Overlayed Charts per Horse/Jockey ---
        st.subheader("📊 Probability vs Historical Top 3 per Year")
        charts_per_row = st.slider("Charts per Row", min_value=1, max_value=4, value=2)
        horses_today = daily_race_df["Horse"].dropna().unique().tolist()

        for i in range(0, len(horses_today), charts_per_row):
            cols = st.columns(charts_per_row)
            for j, col in enumerate(cols):
                idx = i + j
                if idx >= len(horses_today):
                    break
                horse = horses_today[idx]
                # Today's probability
                today_sub = daily_race_df[daily_race_df["Horse"] == horse]
                jockeys_today = today_sub["Jockey"].dropna().unique().tolist()
                for jockey in jockeys_today:
                    with col:
                        st.markdown(f"**{horse} — {jockey}**")
                        prob_value = today_sub[today_sub["Jockey"]==jockey][prob_col].values[0] if prob_col in today_sub.columns else 0
                        # Historical Top3
                        hist_sub = hist_df[(hist_df["Horse"]==horse) & (hist_df["Jockey"]==jockey)]
                        if "Placing" in hist_sub.columns:
                            hist_top3 = hist_sub[hist_sub["Placing"]<=3].copy()
                            hist_top3["Year"] = hist_top3["RaceDate"].dt.year
                            year_counts = hist_top3.groupby("Year").size().reset_index(name="Top3Count").sort_values("Year")
                        else:
                            year_counts = pd.DataFrame(columns=["Year","Top3Count"])

                        # If historical is empty, create dummy year axis
                        if year_counts.empty:
                            year_counts = pd.DataFrame({"Year":[1], "Top3Count":[0]})

                        # Overlay chart
                        fig = go.Figure()
                        # Historical Top3 per year
                        fig.add_trace(go.Bar(
                            x=year_counts["Year"],
                            y=year_counts["Top3Count"],
                            name="Historical Top3",
                            marker_color="orange",
                            opacity=0.6,
                            text=year_counts["Top3Count"],
                            textposition="outside"
                        ))
                        # Today's probability (same x-axis)
                        fig.add_trace(go.Bar(
                            x=year_counts["Year"],
                            y=[prob_value]*len(year_counts),
                            name="Today's Prob",
                            marker_color="blue",
                            opacity=0.6,
                            text=[f"{prob_value:.2f}"]*len(year_counts),
                            textposition="outside"
                        ))
                        fig.update_layout(
                            barmode="overlay",
                            title=f"{horse} — {jockey}: Today's Prob vs Historical Top3",
                            xaxis_title="Year",
                            yaxis_title="Count / Probability",
                            height=300,
                            margin=dict(l=10,r=10,t=35,b=10)
                        )
                        st.plotly_chart(fig, use_container_width=True)


######
# =========================
# TAB 2 — Historical Analysis
# =========================
with tab_history:
    st.header("📚 Historical Analysis — Full Data")
##################################################################################################
    hist_filtered = hist_df.copy()
    if sel_horse!="All": hist_filtered = hist_filtered[hist_filtered["Horse"]==sel_horse]
    if sel_jockey!="All": hist_filtered = hist_filtered[hist_filtered["Jockey"]==sel_jockey]
    if sel_track!="All": hist_filtered = hist_filtered[hist_filtered["Track"]==sel_track]
    if sel_distance!="All": hist_filtered = hist_filtered[hist_filtered["Distance"]==sel_distance]
    if sel_class!="All": hist_filtered = hist_filtered[hist_filtered["Class"]==sel_class]


    
    
    
    
#     hist_filtered = hist_df.copy()
#     if sel_horse!="All": hist_filtered = hist_filtered[hist_filtered["Horse"]==sel_horse]
#     if sel_jockey!="All": hist_filtered = hist_filtered[hist_filtered["Jockey"]==sel_jockey]
#     if sel_track!="All": hist_filtered = hist_filtered["Track"]==sel_track
#     if sel_distance!="All": hist_filtered = hist_filtered["Distance"]==sel_distance
#     if sel_class!="All": hist_filtered = hist_filtered["Class"]==sel_class
###################################################################################
    # KPIs
    total_records = len(hist_filtered)
    total_wins = int((hist_filtered["Placing"]==1).sum()) if "Placing" in hist_filtered.columns else 0
    top_jockey_row = hist_filtered[hist_filtered["Placing"]==1].groupby("Jockey").size().reset_index(name="Wins").sort_values("Wins",ascending=False)
    top_jockey = f"{top_jockey_row.iloc[0]['Jockey']} ({top_jockey_row.iloc[0]['Wins']})" if not top_jockey_row.empty else "-"
    top_horse_row = hist_filtered[hist_filtered["Placing"]==1].groupby("Horse").size().reset_index(name="Wins").sort_values("Wins",ascending=False)
    top_horse = f"{top_horse_row.iloc[0]['Horse']} ({top_horse_row.iloc[0]['Wins']})" if not top_horse_row.empty else "-"

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Records", total_records)
    k2.metric("Total Wins", total_wins)
    k3.metric("Top Jockey", top_jockey)
    k4.metric("Top Horse", top_horse)

    st.markdown("---")
    # Wins by Jockey
    st.subheader("🏆 Wins by Jockey")
    if not hist_filtered.empty and "Placing" in hist_filtered.columns:
        wins_jockey = hist_filtered[hist_filtered["Placing"]==1].groupby("Jockey").size().reset_index(name="Wins")
        if not wins_jockey.empty:
            fig = px.bar(wins_jockey, x="Jockey", y="Wins", title="Wins by Jockey")
            st.plotly_chart(fig, use_container_width=True)
    # Wins by Horse
    st.subheader("🐎 Wins by Horse")
    if not hist_filtered.empty and "Placing" in hist_filtered.columns:
        wins_horse = hist_filtered[hist_filtered["Placing"]==1].groupby("Horse").size().reset_index(name="Wins")
        if not wins_horse.empty:
            fig = px.bar(wins_horse, x="Horse", y="Wins", title="Wins by Horse")
            st.plotly_chart(fig, use_container_width=True)
    # Yearly trend
    st.subheader("📈 Yearly Wins Trend")
    if "RaceDate" in hist_filtered.columns and not hist_filtered["RaceDate"].isna().all() and "Placing" in hist_filtered.columns:
        hist_filtered["Year"] = hist_filtered["RaceDate"].dt.year
        yearly = hist_filtered[hist_filtered["Placing"]==1].groupby("Year").size().reset_index(name="Wins").sort_values("Year")
        if not yearly.empty:
            fig = px.line(yearly, x="Year", y="Wins", markers=True, title="Yearly Wins")
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.subheader("Sample Records")
    st.dataframe(hist_filtered.head(200))


st.markdown("""
---
**Disclaimer:** This app is for informational and entertainment purposes only. No guarantee of accuracy is provided, and we are not responsible for any decisions made using this data.
""")


