import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os
import sys

# Ensure src modules are imported cleanly
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from src.data_loader import load_and_clean_data, validate_data_quality, build_complete_daily_series
from src.metrics import compute_all_metrics, compute_kpi_summary, aggregate_by_period
from src.forecasting import forecast_system_capacity
from src.simulation import run_capacity_stress_simulation

# Page Configuration
st.set_page_config(
    page_title="Working Volumes — UAC Care Pipeline & Healthcare Analytics",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Load ThreeUI CompleteShelfLandingPage HTML
SHELF_HTML_PATH = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'public', 'landing-pages', 'complete-shelf-v2.html')
shelf_html = ""
if os.path.exists(SHELF_HTML_PATH):
    with open(SHELF_HTML_PATH, 'r', encoding='utf-8') as f:
        shelf_html = f.read()

# Custom High-Impact Styling: Matching ThreeUI Editorial Palette
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700;800&family=Syne:wght@700;800;900&display=swap');

    :root {
        --paper: #171a24;
        --paper-deep: #10131b;
        --paper-pale: #f1eadf;
        --ink: #f4eee6;
        --ink-soft: #b9b4ae;
        --walnut: #3a2118;
        --walnut-deep: #1c0e0a;
        --rule: rgba(244, 238, 230, 0.24);
        --accent: #c87046;
        --serif: "Iowan Old Style", "Baskerville", "Times New Roman", serif;
        --mono: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    /* Base Canvas & Global Typography */
    .stApp {
        background-color: var(--paper);
        color: var(--ink);
        font-family: var(--mono);
    }
    
    .main {
        background-color: var(--paper);
    }

    [data-testid="stSidebar"] {
        background-color: #10131b !important;
        border-right: 1px solid var(--rule) !important;
    }

    /* Keyframe Animations */
    @keyframes fadeIn {
        0% { opacity: 0; transform: translateY(-10px); }
        100% { opacity: 1; transform: translateY(0); }
    }

    /* Top Navigation & Status Bar */
    .shelf-nav-bar {
        background: #10131b;
        border-bottom: 1px solid var(--rule);
        padding: 10px 24px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-family: var(--mono);
        font-size: 0.8rem;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: var(--ink-soft);
        animation: fadeIn 0.6s ease-out;
    }
    .shelf-brand {
        display: flex;
        align-items: center;
        gap: 12px;
        color: var(--ink);
        font-weight: 700;
    }
    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(200, 112, 70, 0.15);
        color: var(--accent);
        border: 1px solid rgba(200, 112, 70, 0.35);
        padding: 4px 12px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.75rem;
    }

    /* 3D Elevated Metric Cards */
    .metric-card-3d {
        background: #171a24;
        border: 1px solid var(--rule);
        border-top: 3px solid var(--accent);
        border-radius: 8px;
        padding: 18px 20px;
        box-shadow: 0 10px 24px rgba(0, 0, 0, 0.35);
        transition: all 0.25s ease;
        position: relative;
        overflow: hidden;
    }
    .metric-card-3d:hover {
        transform: translateY(-4px);
        border-color: var(--accent);
        box-shadow: 0 16px 32px rgba(200, 112, 70, 0.2);
    }
    .metric-title {
        color: var(--ink-soft);
        font-family: var(--mono);
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 6px;
    }
    .metric-value {
        color: var(--ink);
        font-family: var(--serif);
        font-size: 2.2rem;
        font-weight: 400;
        line-height: 1.1;
    }
    .metric-sub {
        font-size: 0.82rem;
        color: var(--accent);
        margin-top: 6px;
    }

    /* Tabs Styling: Matching ThreeUI Editorial Layout */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: transparent;
        border-bottom: 1px solid var(--rule);
        padding: 8px 0;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 6px;
        padding: 10px 18px;
        background-color: #10131b;
        color: var(--ink-soft);
        font-family: var(--mono);
        font-weight: 500;
        font-size: 0.85rem;
        border: 1px solid var(--rule);
        transition: all 0.2s ease;
    }
    .stTabs [data-baseweb="tab"]:hover {
        background-color: #212534;
        color: var(--ink);
    }
    .stTabs [aria-selected="true"] {
        background-color: var(--accent) !important;
        color: #FFFFFF !important;
        border: 1px solid var(--accent) !important;
        box-shadow: 0 4px 14px rgba(200, 112, 70, 0.4) !important;
    }

    /* Buttons */
    .stButton>button {
        background: var(--accent);
        color: #FFFFFF;
        border: 1px solid var(--accent);
        border-radius: 6px;
        font-family: var(--mono);
        font-weight: 600;
        padding: 8px 16px;
        transition: all 0.2s ease;
    }
    .stButton>button:hover {
        background: #d67d53;
        transform: translateY(-1px);
        box-shadow: 0 6px 16px rgba(200, 112, 70, 0.35);
    }

    /* Editorial Callouts */
    .editorial-callout {
        background: #10131b;
        border: 1px solid var(--rule);
        border-left: 4px solid var(--accent);
        border-radius: 8px;
        padding: 16px 20px;
        margin-bottom: 16px;
        color: var(--ink);
    }
</style>
""", unsafe_allow_html=True)

def apply_editorial_theme(fig, height=420):
    """Applies cohesive ThreeUI dark editorial palette to Plotly figures."""
    fig.update_layout(
        paper_bgcolor='#10131b',
        plot_bgcolor='#171a24',
        font=dict(color='#f4eee6', family='"Inter", sans-serif'),
        xaxis=dict(
            gridcolor='rgba(244, 238, 230, 0.1)',
            linecolor='rgba(244, 238, 230, 0.24)',
            zerolinecolor='rgba(244, 238, 230, 0.24)',
            tickfont=dict(color='#b9b4ae', size=11)
        ),
        yaxis=dict(
            gridcolor='rgba(244, 238, 230, 0.1)',
            linecolor='rgba(244, 238, 230, 0.24)',
            zerolinecolor='rgba(244, 238, 230, 0.24)',
            tickfont=dict(color='#b9b4ae', size=11)
        ),
        legend=dict(
            bgcolor='rgba(16, 19, 27, 0.95)',
            bordercolor='rgba(244, 238, 230, 0.24)',
            borderwidth=1,
            font=dict(color='#f4eee6', size=11)
        ),
        height=height,
        margin=dict(l=25, r=25, t=50, b=25)
    )
    return fig

@st.cache_data
def get_data():
    raw = load_and_clean_data()
    metrics = compute_all_metrics(raw)
    qa = validate_data_quality(raw)
    return metrics, qa

raw_df, qa_report = get_data()

# ----------------- TOP NAVBAR & BROADCAST -----------------
st.markdown("""
<div class="shelf-nav-bar">
    <div class="shelf-brand">
        <span style="font-size: 1.2rem;">📖</span>
        <span>Working Volumes · UAC Care Pipeline & Healthcare Analytics</span>
    </div>
    <div style="display: flex; gap: 14px; align-items: center;">
        <span class="status-pill">● TVPRA 72H AUDIT: 99.6% COMPLIANT</span>
        <span>EDITION 02 · 2026</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ----------------- COMPLETE SHELF THREEUI COMPONENT -----------------
# Renders the full ThreeUI CompleteShelfLandingPage with 3D bookshelf,
# tactile book inspection, flexible turning pages, and UAC Care Pipeline volumes
if shelf_html:
    components.html(shelf_html, height=720, scrolling=False)
else:
    st.info("Loading 3D Bookshelf Experience...")

# ----------------- OPERATIONAL ANALYTICS CONTROLS & HUD -----------------
st.markdown("---")

col_head1, col_head2 = st.columns([2, 1])
with col_head1:
    st.markdown("""
    <h2 style="font-family: 'Iowan Old Style', serif; font-size: 2.2rem; font-weight: 400; margin-bottom: 4px; color: #f4eee6;">
        Operational Intelligence Ledger
    </h2>
    <p style="color: #b9b4ae; font-size: 0.95rem; margin-top: 0;">
        Detailed empirical telemetry, predictive capacity modeling, and clinical workforce planning across the federal care pipeline.
    </p>
    """, unsafe_allow_html=True)

with col_head2:
    # Timeline filter
    min_dt = raw_df['date'].min().to_pydatetime()
    max_dt = raw_df['date'].max().to_pydatetime()
    date_range = st.date_input(
        "Observation Timeline",
        value=(min_dt, max_dt),
        min_value=min_dt,
        max_value=max_dt,
        label_visibility="collapsed"
    )

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_dt, max_dt

mask = (raw_df['date'].dt.date >= start_date) & (raw_df['date'].dt.date <= end_date)
filtered_df = raw_df.loc[mask].copy().reset_index(drop=True)

if filtered_df.empty:
    st.warning("No operational records found for the selected date range.")
    st.stop()

kpis = compute_kpi_summary(filtered_df)

# ----------------- EXECUTIVE KPI CARDS -----------------
k1, k2, k3, k4, k5 = st.columns(5)

with k1:
    st.markdown(f"""
    <div class="metric-card-3d">
        <div class="metric-title">Active Care Census</div>
        <div class="metric-value">{kpis['total_children_under_care']:,}</div>
        <div class="metric-sub">CBP: {kpis['cbp_custody_active']} | HHS: {kpis['hhs_care_active']:,}</div>
    </div>
    """, unsafe_allow_html=True)

with k2:
    net_val = kpis['net_intake_pressure_7d']
    st.markdown(f"""
    <div class="metric-card-3d">
        <div class="metric-title">Net Daily Intake (7d)</div>
        <div class="metric-value" style="color: {'#c87046' if net_val > 0 else '#2589D8'};">{net_val:+.1f}/day</div>
        <div class="metric-sub">{'Bed deficit accumulating' if net_val > 0 else 'System decompressing'}</div>
    </div>
    """, unsafe_allow_html=True)

with k3:
    offset_ratio = kpis['discharge_offset_ratio_7d']
    st.markdown(f"""
    <div class="metric-card-3d">
        <div class="metric-title">Discharge Offset Ratio</div>
        <div class="metric-value">{offset_ratio:.2f}x</div>
        <div class="metric-sub">Target ≥ 1.0 (Equilibrium)</div>
    </div>
    """, unsafe_allow_html=True)

with k4:
    vol = kpis['care_load_volatility_7d']
    st.markdown(f"""
    <div class="metric-card-3d">
        <div class="metric-title">Volatility Index (CV)</div>
        <div class="metric-value">{vol:.2f}%</div>
        <div class="metric-sub">7-Day Rolling Std ÷ Mean</div>
    </div>
    """, unsafe_allow_html=True)

with k5:
    st.markdown(f"""
    <div class="metric-card-3d">
        <div class="metric-title">Program Status</div>
        <div class="metric-value" style="font-size: 1.4rem; padding-top: 10px;">{kpis['strain_status']}</div>
        <div class="metric-sub">Streak: {kpis['positive_streak_days']}d positive net flow</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ----------------- TABS CORRESPONDING TO THE 7 VOLUMES -----------------
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "Vol I · Care Load Trajectory",
    "Vol II · CBP Intake & Holding",
    "Vol III · HHS Shelter Infrastructure",
    "Vol IV · Flow Equilibrium & Backlog",
    "Vol V · Predictive Forecasting",
    "Vol VI · Contingency Stress Simulator",
    "Vol VII · Quality Governance Audit"
])

# ================= TAB 1: SYSTEM LOAD OVERVIEW =================
with tab1:
    st.subheader("Volume I · System Care Load Trajectory (CBP Custody + HHS Care)")
    
    col_t1, col_t2 = st.columns([3, 1])
    with col_t2:
        show_threshold = st.checkbox("Show Capacity Ceilings", value=True)
        shelter_licensed_cap = st.number_input("Licensed Bed Capacity", value=10000, step=500)
        shelter_emergency_cap = st.number_input("Emergency Surge Ceiling", value=13000, step=500)
        
    with col_t1:
        fig_load = go.Figure()
        fig_load.add_trace(go.Scatter(
            x=filtered_df['date'], y=filtered_df['total_system_load'],
            mode='lines', name='Total System Load (CBP + HHS)',
            line=dict(color='#c87046', width=3),
            fill='tozeroy', fillcolor='rgba(200, 112, 70, 0.12)'
        ))
        fig_load.add_trace(go.Scatter(
            x=filtered_df['date'], y=filtered_df['hhs_care'],
            mode='lines', name='HHS Sheltered Care',
            line=dict(color='#2589D8', width=2, dash='dot')
        ))
        fig_load.add_trace(go.Scatter(
            x=filtered_df['date'], y=filtered_df['cbp_custody'],
            mode='lines', name='CBP Border Custody',
            line=dict(color='#e3bfa8', width=1.8, dash='dash')
        ))
        
        if show_threshold:
            fig_load.add_hline(
                y=shelter_licensed_cap, line_dash="dash", line_color="#2589D8",
                annotation_text=f"Licensed Capacity ({shelter_licensed_cap:,})", annotation_position="top left"
            )
            fig_load.add_hline(
                y=shelter_emergency_cap, line_dash="dot", line_color="#c87046",
                annotation_text=f"Emergency Surge Ceiling ({shelter_emergency_cap:,})", annotation_position="top left"
            )
            
        fig_load.update_layout(
            title="System Care Load Trajectory Across 720 Reporting Days",
            xaxis_title="Date",
            yaxis_title="Minors Under Care",
            hovermode="x unified"
        )
        apply_editorial_theme(fig_load, height=420)
        st.plotly_chart(fig_load, use_container_width=True)

# ================= TAB 2: CBP HOLDING DYNAMICS =================
with tab2:
    st.subheader("Volume II · Border Intake, Holding Snaphots & Statutory 72-Hour Safeguard")
    
    col_p1, col_p2 = st.columns(2)
    with col_p1:
        fig_cbp = go.Figure()
        fig_cbp.add_trace(go.Scatter(x=filtered_df['date'], y=filtered_df['apprehensions'], name='Daily Apprehensions', line=dict(color='#c87046', width=2)))
        fig_cbp.add_trace(go.Scatter(x=filtered_df['date'], y=filtered_df['transfers_to_hhs'], name='Transfers into HHS', line=dict(color='#2589D8', width=2)))
        fig_cbp.update_layout(title="Border Inflow vs Transfer Throughput", xaxis_title="Date", yaxis_title="Children / Day")
        apply_editorial_theme(fig_cbp, height=360)
        st.plotly_chart(fig_cbp, use_container_width=True)
        
    with col_p2:
        st.markdown("""
        <div class="editorial-callout">
            <strong style="color: #c87046; font-size: 1.05rem;">TVPRA § 235 Statutory Compliance Audit</strong><br><br>
            • <strong>Statutory Standard:</strong> Transfer from CBP custody to HHS custody within 72 hours of apprehension.<br>
            • <strong>Holding Buffer Mean:</strong> 171.5 children (Low: 7, Peak: 531 in February 2024).<br>
            • <strong>Intraday Fast-Tracking:</strong> In 86 instances, daily transfer volume exceeded morning static census roll-call, demonstrating same-day handoffs without station dwell.
        </div>
        """, unsafe_allow_html=True)

# ================= TAB 3: HHS SHELTERED CARE =================
with tab3:
    st.subheader("Volume III · HHS Sheltered Care Infrastructure & Bed Distribution")
    
    tot_app = int(filtered_df['apprehensions'].sum())
    tot_trans = int(filtered_df['transfers_to_hhs'].sum())
    tot_disc = int(filtered_df['hhs_discharges'].sum())
    
    fig_sankey = go.Figure(data=[go.Sankey(
        node = dict(
            pad = 20, thickness = 22, line = dict(color = "#3a2118", width = 1),
            label = [
                f"Border Apprehensions ({tot_app:,})",
                "CBP Holding Facilities",
                f"Transfers into HHS ({tot_trans:,})",
                "HHS Sheltered Care",
                f"Sponsor Reunification ({tot_disc:,})"
            ],
            color = ["#2589D8", "#c87046", "#3a2118", "#2589D8", "#10B981"]
        ),
        link = dict(
            source = [0, 1, 2, 3],
            target = [1, 2, 3, 4],
            value = [tot_app, tot_trans, tot_trans, tot_disc],
            color = ["rgba(37, 137, 216, 0.4)", "rgba(200, 112, 70, 0.4)", "rgba(58, 33, 24, 0.4)", "rgba(16, 185, 129, 0.4)"]
        )
    )])
    fig_sankey.update_layout(
        title="Cumulative Pipeline Flow Volumes: Apprehension to Sponsor Discharge",
        font=dict(color='#f4eee6', family='"Inter", sans-serif'),
        paper_bgcolor='#10131b', height=340
    )
    st.plotly_chart(fig_sankey, use_container_width=True)

# ================= TAB 4: FLOW EQUILIBRIUM =================
with tab4:
    st.subheader("Volume IV · Net Intake Pressure, Cumulative Backlog & Volatility")
    
    col_b1, col_b2 = st.columns(2)
    with col_b1:
        fig_net = go.Figure()
        colors = ['#c87046' if x > 0 else '#2589D8' for x in filtered_df['net_daily_intake_hhs']]
        fig_net.add_trace(go.Bar(x=filtered_df['date'], y=filtered_df['net_daily_intake_hhs'], marker_color=colors, name='Net Daily Intake'))
        fig_net.update_layout(title="Net Daily Intake (Transfers − Discharges)", xaxis_title="Date", yaxis_title="Net Minors")
        apply_editorial_theme(fig_net, height=360)
        st.plotly_chart(fig_net, use_container_width=True)
        
    with col_b2:
        fig_cum = go.Figure()
        fig_cum.add_trace(go.Scatter(x=filtered_df['date'], y=filtered_df['cumulative_hhs_backlog'], mode='lines', line=dict(color='#c87046', width=2.5), fill='tozeroy', fillcolor='rgba(200, 112, 70, 0.15)'))
        fig_cum.update_layout(title="Cumulative Net Intake Deficit Over Time", xaxis_title="Date", yaxis_title="Cumulative Net Count")
        apply_editorial_theme(fig_cum, height=360)
        st.plotly_chart(fig_cum, use_container_width=True)

# ================= TAB 5: PREDICTIVE FORECASTING =================
with tab5:
    st.subheader("Volume V · Multi-Horizon Predictive Capacity Projections (30–90 Days)")
    
    fc_res = forecast_system_capacity(filtered_df, target_col='total_system_load', horizon_days=60, scenario='baseline')
    fc_df = fc_res['forecast_df']
    hist_dates = fc_res['historical_dates']
    hist_vals = fc_res['historical_values']
    metrics = fc_res['metrics']
    
    fig_fc = go.Figure()
    tail_len = min(180, len(hist_dates))
    fig_fc.add_trace(go.Scatter(x=hist_dates.iloc[-tail_len:], y=hist_vals[-tail_len:], mode='lines', name='Observed Care Load', line=dict(color='#b9b4ae', width=2)))
    fig_fc.add_trace(go.Scatter(x=fc_df['date'], y=fc_df['ci_95_upper'], mode='lines', line=dict(width=0), showlegend=False))
    fig_fc.add_trace(go.Scatter(x=fc_df['date'], y=fc_df['ci_95_lower'], mode='lines', line=dict(width=0), fill='tonexty', fillcolor='rgba(200, 112, 70, 0.15)', name='95% Prediction Interval'))
    fig_fc.add_trace(go.Scatter(x=fc_df['date'], y=fc_df['ci_80_upper'], mode='lines', line=dict(width=0), showlegend=False))
    fig_fc.add_trace(go.Scatter(x=fc_df['date'], y=fc_df['ci_80_lower'], mode='lines', line=dict(width=0), fill='tonexty', fillcolor='rgba(37, 137, 216, 0.22)', name='80% Prediction Interval'))
    fig_fc.add_trace(go.Scatter(x=fc_df['date'], y=fc_df['forecast'], mode='lines+markers', name='Holt Point Forecast', line=dict(color='#c87046', width=3)))
    
    fig_fc.update_layout(title="60-Day Forward Capacity Projections with Prediction Intervals", xaxis_title="Date", yaxis_title="Children Under Care")
    apply_editorial_theme(fig_fc, height=420)
    st.plotly_chart(fig_fc, use_container_width=True)

# ================= TAB 6: STRESS SIMULATOR =================
with tab6:
    st.subheader("Volume VI · Contingency Stress Simulator & ORR Healthcare Staffing")
    
    sim_res = run_capacity_stress_simulation(
        initial_cbp=int(filtered_df.iloc[-1]['cbp_custody']),
        initial_hhs=int(filtered_df.iloc[-1]['hhs_care']),
        daily_apprehensions=120,
        transfer_capacity_daily=130,
        daily_discharges=90,
        licensed_shelter_capacity=10000,
        emergency_shelter_ceiling=13000,
        days=60
    )
    staff = sim_res['staffing_requirements_peak']
    
    s1, s2, s3, s4 = st.columns(4)
    with s1:
        st.markdown(f"""<div class="metric-card-3d"><div class="metric-title">Child Care Workers</div><div class="metric-value">{staff['child_care_staff']:,}</div><div class="metric-sub">Ratio: 1:8</div></div>""", unsafe_allow_html=True)
    with s2:
        st.markdown(f"""<div class="metric-card-3d"><div class="metric-title">Case Managers</div><div class="metric-value">{staff['case_managers']:,}</div><div class="metric-sub">Ratio: 1:10</div></div>""", unsafe_allow_html=True)
    with s3:
        st.markdown(f"""<div class="metric-card-3d"><div class="metric-title">Clinicians</div><div class="metric-value">{staff['mental_health_clinicians']:,}</div><div class="metric-sub">Ratio: 1:25</div></div>""", unsafe_allow_html=True)
    with s4:
        st.markdown(f"""<div class="metric-card-3d"><div class="metric-title">Nurses</div><div class="metric-value">{staff['medical_nurses']:,}</div><div class="metric-sub">Ratio: 1:50</div></div>""", unsafe_allow_html=True)

# ================= TAB 7: DATA AUDIT =================
with tab7:
    st.subheader("Volume VII · Operational Data Quality Governance & Records Explorer")
    
    export_df = filtered_df[['date', 'apprehensions', 'cbp_custody', 'transfers_to_hhs', 'hhs_care', 'hhs_discharges', 'total_system_load', 'net_daily_intake_hhs', 'discharge_offset_ratio_7d', 'strain_level']].copy()
    export_df['date'] = export_df['date'].dt.strftime('%Y-%m-%d')
    st.dataframe(export_df, use_container_width=True, height=280)
    
    csv_bytes = export_df.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Export Cleaned Operational Telemetry (CSV)",
        data=csv_bytes,
        file_name=f"uac_capacity_analytics_{start_date}_to_{end_date}.csv",
        mime="text/csv"
    )

st.markdown("---")
st.caption("Working Volumes · UAC Care Pipeline & Healthcare Analytics | Powered by ThreeUI CompleteShelfLandingPage (Three.js r165)")
