import os
import sys
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# Set paths
base_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, base_dir)

from src.data_loader import load_and_clean_data
from src.metrics import compute_all_metrics
from src.forecasting import forecast_system_capacity
from src.simulation import run_capacity_stress_simulation

# Color Palette: Oat Cream, Coffee Blue, Tangerine
OAT_CREAM = '#E9E5D6'
OAT_PANEL = '#FAF8F5'
COFFEE_BLUE = '#2589D8'
TANGERINE = '#FF783D'
COFFEE_NAVY = '#133854'
TEXT_DARK = '#182530'
GRID_COLOR = '#E2DDCF'
BORDER_COLOR = '#D5CEBE'

plt.rcParams['font.sans-serif'] = 'Arial'
plt.rcParams['font.size'] = 10
plt.rcParams['figure.dpi'] = 300
plt.rcParams['figure.facecolor'] = OAT_PANEL
plt.rcParams['axes.facecolor'] = '#F4EFE6'
plt.rcParams['axes.edgecolor'] = BORDER_COLOR
plt.rcParams['axes.labelcolor'] = TEXT_DARK
plt.rcParams['xtick.color'] = TEXT_DARK
plt.rcParams['ytick.color'] = TEXT_DARK
plt.rcParams['grid.color'] = GRID_COLOR

fig_dir = os.path.join(base_dir, 'reports', 'figures')
os.makedirs(fig_dir, exist_ok=True)

df = load_and_clean_data()
df = compute_all_metrics(df)

# 1. Figure 1: System Care Load Trajectory (2023-2025)
fig, ax = plt.subplots(figsize=(12, 6))
ax.plot(df['date'], df['total_system_load'], color=COFFEE_BLUE, linewidth=2.5, label='Total System Load (CBP + HHS)')
ax.plot(df['date'], df['hhs_care'], color=COFFEE_NAVY, linewidth=1.8, linestyle='--', label='HHS Sheltered Care')
ax.plot(df['date'], df['cbp_custody'], color=TANGERINE, linewidth=1.6, linestyle=':', label='CBP Custody')

ax.axhline(10000, color=COFFEE_BLUE, linestyle='--', alpha=0.7, label='Licensed Shelter Capacity (10,000)')
ax.axhline(13000, color=TANGERINE, linestyle=':', alpha=0.9, label='Emergency Surge Ceiling (13,000)')
ax.axvline(pd.to_datetime('2024-01-01'), color=BORDER_COLOR, linestyle=':', alpha=0.8)
ax.axvline(pd.to_datetime('2025-01-01'), color=BORDER_COLOR, linestyle=':', alpha=0.8)

ax.text(pd.to_datetime('2023-06-01'), 11500, 'Regime 1: High Base\n(Mean: 8,646)', fontsize=9, fontweight='bold', ha='center', color=TEXT_DARK)
ax.text(pd.to_datetime('2024-06-01'), 11500, 'Regime 2: Peak Inflow\n(CBP Peak: 531)', fontsize=9, fontweight='bold', ha='center', color=TEXT_DARK)
ax.text(pd.to_datetime('2025-06-01'), 11500, 'Regime 3: Structural Relief\n(Mean: 2,543)', fontsize=9, fontweight='bold', ha='center', color=TEXT_DARK)

ax.set_title('Figure 1: Evolution of UAC Care Load and Capacity Regimes (2023–2025)', fontsize=13, fontweight='bold', pad=12, color=TEXT_DARK)
ax.set_ylabel('Children Under Active Federal Care', fontsize=11)
ax.set_xlabel('Reporting Date', fontsize=11)
ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
ax.legend(loc='upper right', frameon=True, facecolor=OAT_PANEL, edgecolor=BORDER_COLOR)
plt.tight_layout()
fig.savefig(os.path.join(fig_dir, 'figure1_care_load_trajectory.png'), facecolor=OAT_PANEL)
plt.close(fig)
print('Generated Figure 1')

# 2. Figure 2: Pipeline Flows
fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(df['date'], df['apprehensions_7d_avg'], color=COFFEE_BLUE, linewidth=2, label='Apprehensions (7d Avg)')
ax.plot(df['date'], df['transfers_7d_avg'], color=COFFEE_NAVY, linewidth=2, label='Transfers into HHS (7d Avg)')
ax.plot(df['date'], df['discharges_7d_avg'], color=TANGERINE, linewidth=2, label='Discharges to Sponsors (7d Avg)')

ax.set_title('Figure 2: Daily Flow Dynamics: Border Apprehensions, HHS Inflow, and Sponsor Outflow', fontsize=13, fontweight='bold', pad=12, color=TEXT_DARK)
ax.set_ylabel('Children Per Day', fontsize=11)
ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
ax.legend(loc='upper right', frameon=True, facecolor=OAT_PANEL, edgecolor=BORDER_COLOR)
plt.tight_layout()
fig.savefig(os.path.join(fig_dir, 'figure2_flow_dynamics.png'), facecolor=OAT_PANEL)
plt.close(fig)
print('Generated Figure 2')

# 3. Figure 3: Net Intake & Cumulative Backlog
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
colors = [TANGERINE if x > 0 else COFFEE_BLUE for x in df['net_daily_intake_hhs']]
ax1.bar(df['date'], df['net_daily_intake_hhs'], color=colors, width=1.5, alpha=0.7)
ax1.plot(df['date'], df['net_intake_7d_avg'], color=COFFEE_NAVY, linewidth=1.5, label='7-Day Net Intake Moving Avg')
ax1.axhline(0, color=BORDER_COLOR, linewidth=1)
ax1.set_title('Figure 3A: Net Daily Intake Pressure (Transfers In − Discharges Out)', fontsize=12, fontweight='bold', color=TEXT_DARK)
ax1.set_ylabel('Net Daily Count', fontsize=10)
ax1.legend(loc='upper right', facecolor=OAT_PANEL, edgecolor=BORDER_COLOR)

ax2.plot(df['date'], df['cumulative_hhs_backlog'], color=TANGERINE, linewidth=2)
ax2.fill_between(df['date'], df['cumulative_hhs_backlog'], color=TANGERINE, alpha=0.2)
ax2.set_title('Figure 3B: Cumulative Net Intake Deficit Over Time', fontsize=12, fontweight='bold', color=TEXT_DARK)
ax2.set_ylabel('Cumulative Count', fontsize=10)
ax2.set_xlabel('Reporting Date', fontsize=11)
ax2.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))

plt.tight_layout()
fig.savefig(os.path.join(fig_dir, 'figure3_net_intake_backlog.png'), facecolor=OAT_PANEL)
plt.close(fig)
print('Generated Figure 3')

# 4. Figure 4: Discharge Offset Ratio & Volatility
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
ax1.plot(df['date'], df['discharge_offset_ratio_7d'], color=COFFEE_BLUE, linewidth=2)
ax1.axhline(1.0, color='#10B981', linestyle='--', linewidth=1.2, label='Parity / Equilibrium (1.0x)')
ax1.axhline(0.85, color=TANGERINE, linestyle=':', linewidth=1.4, label='Strain Threshold (0.85x)')
ax1.set_title('Figure 4A: 7-Day Discharge Offset Ratio (Discharges ÷ Transfers)', fontsize=12, fontweight='bold', color=TEXT_DARK)
ax1.set_ylabel('Ratio', fontsize=10)
ax1.legend(loc='upper right', facecolor=OAT_PANEL, edgecolor=BORDER_COLOR)

ax2.plot(df['date'], df['volatility_index_7d'], color=TANGERINE, linewidth=1.8)
ax2.set_title('Figure 4B: Care Load Volatility Index (Rolling Coefficient of Variation %)', fontsize=12, fontweight='bold', color=TEXT_DARK)
ax2.set_ylabel('Volatility (CV %)', fontsize=10)
ax2.set_xlabel('Reporting Date', fontsize=11)
ax2.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))

plt.tight_layout()
fig.savefig(os.path.join(fig_dir, 'figure4_offset_ratio_volatility.png'), facecolor=OAT_PANEL)
plt.close(fig)
print('Generated Figure 4')

# 5. Figure 5: Forecast Projections
fc_res = forecast_system_capacity(df, target_col='total_system_load', horizon_days=60, scenario='baseline')
fc_df = fc_res['forecast_df']
hist_dates = fc_res['historical_dates']
hist_vals = fc_res['historical_values']

fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(hist_dates.iloc[-120:], hist_vals[-120:], color='#64748b', linewidth=2, label='Observed Care Load')
ax.plot(fc_df['date'], fc_df['forecast'], color=COFFEE_BLUE, linewidth=2.5, linestyle='-', label='Holt Point Forecast (60 Days)')
ax.fill_between(fc_df['date'], fc_df['ci_95_lower'], fc_df['ci_95_upper'], color=TANGERINE, alpha=0.15, label='95% Prediction Interval')
ax.fill_between(fc_df['date'], fc_df['ci_80_lower'], fc_df['ci_80_upper'], color=COFFEE_BLUE, alpha=0.22, label='80% Prediction Interval')

ax.set_title('Figure 5: Predictive Capacity Projection with 80% & 95% Confidence Bounds', fontsize=13, fontweight='bold', pad=12, color=TEXT_DARK)
ax.set_ylabel('Total Care Census', fontsize=11)
ax.set_xlabel('Date', fontsize=11)
ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
ax.legend(loc='upper right', frameon=True, facecolor=OAT_PANEL, edgecolor=BORDER_COLOR)
plt.tight_layout()
fig.savefig(os.path.join(fig_dir, 'figure5_capacity_forecast.png'), facecolor=OAT_PANEL)
plt.close(fig)
print('Generated Figure 5')

# 6. Figure 6: Simulation Stress Test
sim_res = run_capacity_stress_simulation(
    initial_cbp=50, initial_hhs=2500, daily_apprehensions=150,
    transfer_capacity_daily=140, daily_discharges=80, licensed_shelter_capacity=8000,
    emergency_shelter_ceiling=11000, days=60
)
sim_df = sim_res['simulation_df']

fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(sim_df['day'], sim_df['hhs_care'], color=COFFEE_BLUE, linewidth=2.5, label='HHS Sheltered Care')
ax.plot(sim_df['day'], sim_df['cbp_custody'], color=TANGERINE, linewidth=2, linestyle='--', label='CBP Custody Buffer')
ax.axhline(8000, color=COFFEE_BLUE, linestyle='--', label='Licensed Capacity (8,000 Beds)')
ax.axhline(11000, color=TANGERINE, linestyle=':', label='Emergency Ceiling (11,000 Beds)')

ax.set_title('Figure 6: Influx Stress Simulation: Daily Apprehensions (150) vs Daily Discharges (80)', fontsize=13, fontweight='bold', pad=12, color=TEXT_DARK)
ax.set_ylabel('Simulated Census', fontsize=11)
ax.set_xlabel('Simulation Day', fontsize=11)
ax.legend(loc='upper left', frameon=True, facecolor=OAT_PANEL, edgecolor=BORDER_COLOR)
plt.tight_layout()
fig.savefig(os.path.join(fig_dir, 'figure6_influx_simulation.png'), facecolor=OAT_PANEL)
plt.close(fig)
print('Generated Figure 6')

print('All publication figures successfully updated with Oat Cream, Coffee Blue, and Tangerine theme.')
