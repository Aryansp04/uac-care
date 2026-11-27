import pandas as pd
import numpy as np
from typing import Dict, Any

def compute_all_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Computes healthcare capacity, care pipeline flows, pressure indices,
    and stress indicators across CBP and HHS operations.
    """
    m_df = df.copy()
    
    # Ensure sorted by date
    m_df = m_df.sort_values('date').reset_index(drop=True)
    
    # 1. Total System Load (Active care census across both CBP & HHS)
    m_df['total_system_load'] = m_df['cbp_custody'] + m_df['hhs_care']
    
    # 2. Pipeline Flows and Net Inflow
    # HHS-level net daily intake
    m_df['net_daily_intake_hhs'] = m_df['transfers_to_hhs'] - m_df['hhs_discharges']
    
    # Whole-pipeline net intake (Apprehensions entering vs Discharges exiting)
    m_df['net_pipeline_flow'] = m_df['apprehensions'] - m_df['hhs_discharges']
    
    # 3. Growth Rates (Day-over-day percentage change)
    m_df['system_load_growth_pct'] = m_df['total_system_load'].pct_change() * 100
    m_df['hhs_care_growth_pct'] = m_df['hhs_care'].pct_change() * 100
    m_df['cbp_custody_growth_pct'] = m_df['cbp_custody'].pct_change() * 100
    
    # Replace inf and fill na
    m_df['system_load_growth_pct'] = m_df['system_load_growth_pct'].replace([np.inf, -np.inf], 0).fillna(0)
    m_df['hhs_care_growth_pct'] = m_df['hhs_care_growth_pct'].replace([np.inf, -np.inf], 0).fillna(0)
    m_df['cbp_custody_growth_pct'] = m_df['cbp_custody_growth_pct'].replace([np.inf, -np.inf], 0).fillna(0)
    
    # 4. Backlog Accumulation Indicators
    # Cumulative net intake
    m_df['cumulative_hhs_backlog'] = m_df['net_daily_intake_hhs'].cumsum()
    m_df['cumulative_pipeline_backlog'] = m_df['net_pipeline_flow'].cumsum()
    
    # Consecutive days of positive net intake (streaks)
    streak = 0
    streaks = []
    for val in m_df['net_daily_intake_hhs']:
        if val > 0:
            streak += 1
        else:
            streak = 0
        streaks.append(streak)
    m_df['positive_net_streak_days'] = streaks
    
    # 5. Rolling Smoothers and Trends
    windows = [7, 14, 30]
    for w in windows:
        m_df[f'total_load_{w}d_avg'] = m_df['total_system_load'].rolling(window=w, min_periods=1).mean()
        m_df[f'hhs_care_{w}d_avg'] = m_df['hhs_care'].rolling(window=w, min_periods=1).mean()
        m_df[f'cbp_custody_{w}d_avg'] = m_df['cbp_custody'].rolling(window=w, min_periods=1).mean()
        m_df[f'apprehensions_{w}d_avg'] = m_df['apprehensions'].rolling(window=w, min_periods=1).mean()
        m_df[f'transfers_{w}d_avg'] = m_df['transfers_to_hhs'].rolling(window=w, min_periods=1).mean()
        m_df[f'discharges_{w}d_avg'] = m_df['hhs_discharges'].rolling(window=w, min_periods=1).mean()
        m_df[f'net_intake_{w}d_avg'] = m_df['net_daily_intake_hhs'].rolling(window=w, min_periods=1).mean()
        
        # Rolling standard deviation for volatility
        m_df[f'total_load_{w}d_std'] = m_df['total_system_load'].rolling(window=w, min_periods=2).std().fillna(0)
        
    # 6. Care Load Volatility Index (CV % = 7-day rolling std / 7-day rolling mean * 100)
    m_df['volatility_index_7d'] = (m_df['total_load_7d_std'] / m_df['total_load_7d_avg'] * 100).fillna(0)
    
    # 7. Discharge Offset Ratio (Discharges / Transfers smoothed over 7 days)
    # A ratio >= 1.0 means shelter discharges outpace or match new arrivals into HHS.
    # A ratio < 1.0 signals accumulating bed deficits.
    smooth_trans = m_df['transfers_7d_avg'].replace(0, np.nan)
    m_df['discharge_offset_ratio_7d'] = (m_df['discharges_7d_avg'] / smooth_trans).fillna(1.0).round(3)
    
    # 8. Capacity Stress Status Classification
    # Baseline percentiles computed on overall dataset
    p80_load = m_df['total_system_load'].quantile(0.80)
    p50_load = m_df['total_system_load'].quantile(0.50)
    
    def classify_strain(row):
        load = row['total_system_load']
        offset = row['discharge_offset_ratio_7d']
        streak_val = row['positive_net_streak_days']
        
        if load >= p80_load or streak_val >= 5 or offset < 0.8:
            return 'High Strain'
        elif load >= p50_load or offset < 1.0:
            return 'Moderate Strain'
        else:
            return 'Relief / Balanced'
            
    m_df['strain_level'] = m_df.apply(classify_strain, axis=1)
    
    return m_df

def compute_kpi_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Computes overall summary KPIs and recent period metrics for cards.
    """
    latest = df.iloc[-1]
    prev_7d = df.iloc[-8] if len(df) >= 8 else df.iloc[0]
    
    # Compute 7-day averages for current state
    last_7 = df.tail(7)
    
    kpis = {
        'current_date': latest['date'].strftime('%b %d, %Y'),
        'total_children_under_care': int(latest['total_system_load']),
        'total_care_change_7d': int(latest['total_system_load'] - prev_7d['total_system_load']),
        'hhs_care_active': int(latest['hhs_care']),
        'cbp_custody_active': int(latest['cbp_custody']),
        'net_intake_pressure_7d': round(float(last_7['net_daily_intake_hhs'].mean()), 1),
        'discharge_offset_ratio_7d': round(float(latest['discharge_offset_ratio_7d']), 2),
        'care_load_volatility_7d': round(float(latest['volatility_index_7d']), 2),
        'positive_streak_days': int(latest['positive_net_streak_days']),
        'strain_status': latest['strain_level'],
        # Cumulative program volume
        'total_apprehensions_program': int(df['apprehensions'].sum()),
        'total_transfers_program': int(df['transfers_to_hhs'].sum()),
        'total_discharges_program': int(df['hhs_discharges'].sum()),
        # Historical extremes
        'peak_system_load': int(df['total_system_load'].max()),
        'peak_system_load_date': df.loc[df['total_system_load'].idxmax(), 'date'].strftime('%b %d, %Y'),
        'lowest_system_load': int(df['total_system_load'].min()),
        'lowest_system_load_date': df.loc[df['total_system_load'].idxmin(), 'date'].strftime('%b %d, %Y')
    }
    return kpis

def aggregate_by_period(df: pd.DataFrame, freq: str = 'W') -> pd.DataFrame:
    """
    Aggregates metrics by frequency:
    'W' (Weekly) or 'ME'/'M' (Monthly).
    """
    df_temp = df.copy().set_index('date')
    
    agg_rules = {
        'total_system_load': 'mean',
        'hhs_care': 'mean',
        'cbp_custody': 'mean',
        'apprehensions': 'sum',
        'transfers_to_hhs': 'sum',
        'hhs_discharges': 'sum',
        'net_daily_intake_hhs': 'sum',
        'net_pipeline_flow': 'sum',
        'volatility_index_7d': 'mean',
        'discharge_offset_ratio_7d': 'mean'
    }
    
    # Handle pandas version frequency naming ('M' vs 'ME')
    f = 'ME' if freq.upper() == 'M' else freq
    try:
        grouped = df_temp.resample(f).agg(agg_rules)
    except ValueError:
        grouped = df_temp.resample(freq).agg(agg_rules)
        
    return grouped.reset_index()
