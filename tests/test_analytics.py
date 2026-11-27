import unittest
import pandas as pd
import numpy as np
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.data_loader import load_and_clean_data, validate_data_quality, build_complete_daily_series
from src.metrics import compute_all_metrics, compute_kpi_summary, aggregate_by_period
from src.forecasting import forecast_system_capacity, holt_linear_forecast
from src.simulation import run_capacity_stress_simulation

class TestUACAnalytics(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        cls.df = load_and_clean_data()
        cls.metrics_df = compute_all_metrics(cls.df)
        
    def test_data_loader_shape_and_columns(self):
        self.assertGreater(len(self.df), 700)
        expected_cols = {'date', 'apprehensions', 'cbp_custody', 'transfers_to_hhs', 'hhs_care', 'hhs_discharges'}
        self.assertTrue(expected_cols.issubset(set(self.df.columns)))
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(self.df['date']))
        
    def test_data_quality_validation(self):
        qa = validate_data_quality(self.df)
        self.assertEqual(qa['duplicate_dates_count'], 0)
        self.assertEqual(qa['discharges_gt_hhs_count'], 0)
        self.assertIn('transfers_gt_custody_count', qa)
        
    def test_derived_metrics_calculations(self):
        # Total System Load must equal CBP Custody + HHS Care
        expected_load = self.metrics_df['cbp_custody'] + self.metrics_df['hhs_care']
        pd.testing.assert_series_equal(self.metrics_df['total_system_load'], expected_load, check_names=False)
        
        # Net Daily Intake must equal Transfers - Discharges
        expected_net = self.metrics_df['transfers_to_hhs'] - self.metrics_df['hhs_discharges']
        pd.testing.assert_series_equal(self.metrics_df['net_daily_intake_hhs'], expected_net, check_names=False)
        
        # Check non-negativity of stock variables
        self.assertTrue((self.metrics_df['total_system_load'] >= 0).all())
        self.assertTrue((self.metrics_df['hhs_care'] >= 0).all())
        
    def test_kpi_summary(self):
        kpis = compute_kpi_summary(self.metrics_df)
        self.assertIn('total_children_under_care', kpis)
        self.assertIn('discharge_offset_ratio_7d', kpis)
        self.assertIn('peak_system_load', kpis)
        self.assertGreater(kpis['peak_system_load'], 0)
        
    def test_period_aggregation(self):
        weekly = aggregate_by_period(self.metrics_df, freq='W')
        self.assertGreater(len(weekly), 50)
        self.assertIn('total_system_load', weekly.columns)
        
    def test_forecasting_module(self):
        res = forecast_system_capacity(self.metrics_df, target_col='total_system_load', horizon_days=30)
        forecast_df = res['forecast_df']
        self.assertEqual(len(forecast_df), 30)
        self.assertIn('forecast', forecast_df.columns)
        self.assertIn('ci_95_upper', forecast_df.columns)
        self.assertTrue((forecast_df['ci_95_upper'] >= forecast_df['forecast']).all())
        self.assertTrue((forecast_df['forecast'] >= forecast_df['ci_95_lower']).all())
        
    def test_capacity_simulation(self):
        sim = run_capacity_stress_simulation(
            initial_cbp=50,
            initial_hhs=2500,
            daily_apprehensions=150,
            transfer_capacity_daily=150,
            daily_discharges=100,
            licensed_shelter_capacity=5000,
            days=60
        )
        self.assertIn('simulation_df', sim)
        self.assertEqual(len(sim['simulation_df']), 61)
        self.assertIn('staffing_requirements_peak', sim)
        self.assertGreater(sim['staffing_requirements_peak']['child_care_staff'], 0)
        
if __name__ == '__main__':
    unittest.main()
