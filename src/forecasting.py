import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error

def holt_linear_forecast(series: np.ndarray, horizon: int = 60, alpha: float = 0.3, beta: float = 0.1) -> np.ndarray:
    """
    Holt's Linear Trend Exponential Smoothing.
    Returns array of forecasted values for `horizon` steps.
    """
    n = len(series)
    if n < 2:
        return np.repeat(series[-1] if n == 1 else 0, horizon)
    
    # Initialize level and trend
    level = series[0]
    trend = series[1] - series[0]
    
    for t in range(1, n):
        val = series[t]
        last_level = level
        level = alpha * val + (1 - alpha) * (level + trend)
        trend = beta * (level - last_level) + (1 - beta) * trend
        
    forecasts = [level + (h + 1) * trend for h in range(horizon)]
    # Ensure non-negative capacity
    return np.maximum(0, np.array(forecasts))

def build_autoregressive_features(series: pd.Series, lags: list = [1, 2, 3, 7, 14]) -> Tuple[pd.DataFrame, pd.Series]:
    """
    Constructs autoregressive lag features for supervised time series forecasting.
    """
    df_feat = pd.DataFrame({'y': series})
    for lag in lags:
        df_feat[f'lag_{lag}'] = df_feat['y'].shift(lag)
    df_feat['rolling_mean_7'] = df_feat['y'].shift(1).rolling(7).mean()
    df_feat['rolling_std_7'] = df_feat['y'].shift(1).rolling(7).std().fillna(0)
    
    df_clean = df_feat.dropna()
    X = df_clean.drop(columns=['y'])
    y = df_clean['y']
    return X, y

def forecast_system_capacity(
    df: pd.DataFrame,
    target_col: str = 'total_system_load',
    horizon_days: int = 60,
    scenario: str = 'baseline'
) -> Dict[str, Any]:
    """
    Forecasts upcoming care load over horizon_days.
    Provides baseline, lower/upper confidence intervals (80% and 95%),
    and test-set validation metrics.
    """
    clean_series = df[['date', target_col]].dropna().sort_values('date').reset_index(drop=True)
    dates = clean_series['date']
    y_vals = clean_series[target_col].values
    
    n_total = len(y_vals)
    test_size = min(60, int(n_total * 0.15))
    train_vals = y_vals[:-test_size]
    test_vals = y_vals[-test_size:]
    
    # Backtest evaluation
    backtest_pred = holt_linear_forecast(train_vals, horizon=test_size, alpha=0.35, beta=0.08)
    mae = mean_absolute_error(test_vals, backtest_pred)
    rmse = np.sqrt(mean_squared_error(test_vals, backtest_pred))
    mape = np.mean(np.abs((test_vals - backtest_pred) / np.maximum(test_vals, 1))) * 100
    
    # Full model forecast
    last_date = dates.iloc[-1]
    future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=horizon_days, freq='D')
    
    # Base Holt forecast
    full_pred = holt_linear_forecast(y_vals, horizon=horizon_days, alpha=0.35, beta=0.08)
    
    # Apply Scenario Multipliers if applicable
    scenario_desc = "Current pipeline trend continuation"
    if scenario == 'surge_mild':
        # +20% inflow pressure gradually compounding
        multiplier = 1.0 + (np.linspace(0, 0.20, horizon_days))
        full_pred = full_pred * multiplier
        scenario_desc = "Mild Inflow Surge (+20% gradual intake increase)"
    elif scenario == 'surge_severe':
        # +50% rapid influx shock
        multiplier = 1.0 + (np.linspace(0.05, 0.50, horizon_days))
        full_pred = full_pred * multiplier
        scenario_desc = "Severe Border Surge (+50% rapid intake shock)"
    elif scenario == 'rapid_reunification':
        # Accelerated discharge operations (-25% active census)
        multiplier = 1.0 - (np.linspace(0, 0.25, horizon_days))
        full_pred = np.maximum(500, full_pred * multiplier)
        scenario_desc = "Accelerated Sponsor Reunification (Discharges +25%)"
    elif scenario == 'policy_pause':
        # Minimal inflows, gradual discharge drawdown
        multiplier = np.exp(-0.015 * np.arange(horizon_days))
        full_pred = np.maximum(300, full_pred * multiplier)
        scenario_desc = "Enforcement Pause / Minimal Apprehensions (Exponential Runoff)"
        
    # Historical residual variance for prediction bands
    residuals = y_vals[-test_size:] - backtest_pred
    std_res = np.std(residuals) if len(residuals) > 0 else 50.0
    
    # Prediction uncertainty widens with sqrt(step)
    step_factors = np.sqrt(np.arange(1, horizon_days + 1))
    ci_80_lower = np.maximum(0, full_pred - 1.28 * std_res * step_factors)
    ci_80_upper = full_pred + 1.28 * std_res * step_factors
    ci_95_lower = np.maximum(0, full_pred - 1.96 * std_res * step_factors)
    ci_95_upper = full_pred + 1.96 * std_res * step_factors
    
    forecast_df = pd.DataFrame({
        'date': future_dates,
        'forecast': np.round(full_pred, 1),
        'ci_80_lower': np.round(ci_80_lower, 1),
        'ci_80_upper': np.round(ci_80_upper, 1),
        'ci_95_lower': np.round(ci_95_lower, 1),
        'ci_95_upper': np.round(ci_95_upper, 1)
    })
    
    return {
        'forecast_df': forecast_df,
        'historical_dates': dates,
        'historical_values': y_vals,
        'metrics': {
            'MAE': round(float(mae), 2),
            'RMSE': round(float(rmse), 2),
            'MAPE': round(float(mape), 2),
            'test_days_evaluated': test_size
        },
        'scenario': scenario,
        'scenario_description': scenario_desc
    }
