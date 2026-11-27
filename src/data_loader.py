import os
import pandas as pd
import numpy as np
from typing import Tuple, Dict, Any

RAW_DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "dataset.csv")

COLUMN_MAPPING = {
    'Children apprehended and placed in CBP custody*': 'apprehensions',
    'Children apprehended and placed in CBP custody': 'apprehensions',
    'Children in CBP custody': 'cbp_custody',
    'Children transferred out of CBP custody': 'transfers_to_hhs',
    'Children in HHS Care': 'hhs_care',
    'Children discharged from HHS Care': 'hhs_discharges'
}

def load_and_clean_data(file_path: str = RAW_DATA_PATH) -> pd.DataFrame:
    """
    Loads raw UAC daily operations data, cleans column names, converts datatypes,
    and sorts chronologically.
    """
    df = pd.read_csv(file_path)
    df = df.dropna(how='all').copy()
    
    # Strip spaces and normalize column names
    clean_cols = {}
    for col in df.columns:
        norm = col.strip().replace('*', '')
        if norm in COLUMN_MAPPING:
            clean_cols[col] = COLUMN_MAPPING[norm]
        elif col in COLUMN_MAPPING:
            clean_cols[col] = COLUMN_MAPPING[col]
        else:
            clean_cols[col] = norm.lower().replace(' ', '_')
    df = df.rename(columns=clean_cols)
    
    # Clean numeric fields
    numeric_cols = ['apprehensions', 'cbp_custody', 'transfers_to_hhs', 'hhs_care', 'hhs_discharges']
    for col in numeric_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.replace(',', '', regex=False).str.strip()
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Parse Date
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df = df.dropna(subset=['date']).copy()
    df = df.sort_values('date').reset_index(drop=True)
    
    return df

def validate_data_quality(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Performs integrity and logical constraint validation.
    Returns audit statistics and flagged records.
    """
    results = {}
    
    # 1. Date continuity
    min_date = df['date'].min()
    max_date = df['date'].max()
    full_date_range = pd.date_range(start=min_date, end=max_date, freq='D')
    missing_dates = full_date_range.difference(df['date'])
    
    results['min_date'] = min_date
    results['max_date'] = max_date
    results['total_records'] = len(df)
    results['calendar_span_days'] = len(full_date_range)
    results['missing_reporting_days_count'] = len(missing_dates)
    results['missing_dates'] = [d.strftime('%Y-%m-%d') for d in missing_dates]
    
    # Check for duplicate dates
    dup_mask = df.duplicated(subset=['date'], keep=False)
    results['duplicate_dates_count'] = dup_mask.sum()
    
    # 2. Constraint validation
    # Constraint A: Transfers <= CBP Custody (Instantaneous census check)
    trans_gt_custody = df[df['transfers_to_hhs'] > df['cbp_custody']]
    results['transfers_gt_custody_count'] = len(trans_gt_custody)
    
    # Constraint A2: Transfers <= CBP Custody + Apprehensions (Dynamic inflow check)
    trans_gt_available = df[df['transfers_to_hhs'] > (df['cbp_custody'] + df['apprehensions'])]
    results['transfers_gt_available_count'] = len(trans_gt_available)
    results['transfers_gt_available_samples'] = trans_gt_available[['date', 'apprehensions', 'cbp_custody', 'transfers_to_hhs']].to_dict(orient='records')
    
    # Constraint B: Discharges <= HHS Care
    disc_gt_hhs = df[df['hhs_discharges'] > df['hhs_care']]
    results['discharges_gt_hhs_count'] = len(disc_gt_hhs)
    
    # 3. Non-negativity validation
    negatives = {}
    for col in ['apprehensions', 'cbp_custody', 'transfers_to_hhs', 'hhs_care', 'hhs_discharges']:
        neg_count = (df[col] < 0).sum()
        if neg_count > 0:
            negatives[col] = neg_count
    results['negative_values'] = negatives
    
    return results

def build_complete_daily_series(df: pd.DataFrame, fill_method: str = 'smart') -> pd.DataFrame:
    """
    Creates a continuous daily time series index.
    Stocks (cbp_custody, hhs_care) are forward-filled.
    Flows (apprehensions, transfers_to_hhs, hhs_discharges) are linearly interpolated or forward-filled.
    """
    df_indexed = df.set_index('date').sort_index()
    min_date = df_indexed.index.min()
    max_date = df_indexed.index.max()
    full_idx = pd.date_range(start=min_date, end=max_date, freq='D', name='date')
    
    resampled = df_indexed.reindex(full_idx)
    
    # Stock variables represent overnight census -> forward-fill
    resampled['cbp_custody'] = resampled['cbp_custody'].ffill()
    resampled['hhs_care'] = resampled['hhs_care'].ffill()
    
    if fill_method == 'smart':
        # Flows: for gaps, interpolate linearly to preserve aggregate volume
        resampled['apprehensions'] = resampled['apprehensions'].interpolate(method='time').round(1)
        resampled['transfers_to_hhs'] = resampled['transfers_to_hhs'].interpolate(method='time').round(1)
        resampled['hhs_discharges'] = resampled['hhs_discharges'].interpolate(method='time').round(1)
    elif fill_method == 'zero':
        resampled['apprehensions'] = resampled['apprehensions'].fillna(0)
        resampled['transfers_to_hhs'] = resampled['transfers_to_hhs'].fillna(0)
        resampled['hhs_discharges'] = resampled['hhs_discharges'].fillna(0)
    else:
        resampled = resampled.ffill()
        
    return resampled.reset_index()

if __name__ == '__main__':
    data = load_and_clean_data()
    print("Loaded data shape:", data.shape)
    qa = validate_data_quality(data)
    print("QA Summary:")
    for k, v in qa.items():
        if k != 'missing_dates' and k != 'transfers_gt_available_samples':
            print(f"  {k}: {v}")
