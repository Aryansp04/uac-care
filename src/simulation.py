import numpy as np
import pandas as pd
from typing import Dict, Any

def run_capacity_stress_simulation(
    initial_cbp: int,
    initial_hhs: int,
    daily_apprehensions: float,
    transfer_capacity_daily: float,
    daily_discharges: float,
    licensed_shelter_capacity: int = 10000,
    emergency_shelter_ceiling: int = 13000,
    days: int = 60,
    staffing_ratio_child_care: int = 8,
    staffing_ratio_case_mgr: int = 10,
    staffing_ratio_clinician: int = 25,
    staffing_ratio_nurse: int = 50
) -> Dict[str, Any]:
    """
    Simulates forward pipeline behavior under customizable operational parameters.
    Evaluates capacity strain, shelter breach dates, and required healthcare staffing.
    """
    cbp_levels = [initial_cbp]
    hhs_levels = [initial_hhs]
    total_loads = [initial_cbp + initial_hhs]
    daily_net_flows = []
    
    cbp = float(initial_cbp)
    hhs = float(initial_hhs)
    
    breach_licensed_day = None
    breach_emergency_day = None
    
    for d in range(1, days + 1):
        # CBP dynamics:
        # Apprehensions enter CBP
        cbp += daily_apprehensions
        # Transfers leave CBP into HHS (bounded by CBP available and transfer logistics capacity)
        transfers = min(cbp, transfer_capacity_daily)
        cbp -= transfers
        
        # HHS dynamics:
        # Transfers enter HHS, Discharges exit
        hhs += transfers
        # Discharges leave HHS (bounded by HHS population and vetting throughput)
        actual_discharges = min(hhs, daily_discharges)
        hhs -= actual_discharges
        
        cbp_levels.append(round(cbp, 1))
        hhs_levels.append(round(hhs, 1))
        total_loads.append(round(cbp + hhs, 1))
        daily_net_flows.append(round(transfers - actual_discharges, 1))
        
        # Check breaches
        if breach_licensed_day is None and hhs >= licensed_shelter_capacity:
            breach_licensed_day = d
        if breach_emergency_day is None and hhs >= emergency_shelter_ceiling:
            breach_emergency_day = d
            
    sim_dates = range(0, days + 1)
    df_sim = pd.DataFrame({
        'day': sim_dates,
        'cbp_custody': cbp_levels,
        'hhs_care': hhs_levels,
        'total_system_load': total_loads
    })
    
    peak_hhs = max(hhs_levels)
    peak_total = max(total_loads)
    peak_utilization = (peak_hhs / licensed_shelter_capacity) * 100
    
    # Required daily discharge rate to keep HHS care stable at initial_hhs
    # Equilibrium: Inflow to HHS == Outflow from HHS -> transfers == discharges
    sustainable_daily_discharge = min(transfer_capacity_daily, daily_apprehensions)
    
    # Staffing calculations at peak load
    required_caregivers = int(np.ceil(peak_hhs / staffing_ratio_child_care))
    required_case_managers = int(np.ceil(peak_hhs / staffing_ratio_case_mgr))
    required_clinicians = int(np.ceil(peak_hhs / staffing_ratio_clinician))
    required_nurses = int(np.ceil(peak_hhs / staffing_ratio_nurse))
    
    return {
        'simulation_df': df_sim,
        'peak_hhs_load': int(peak_hhs),
        'peak_total_load': int(peak_total),
        'peak_utilization_pct': round(peak_utilization, 1),
        'breach_licensed_day': breach_licensed_day,
        'breach_emergency_day': breach_emergency_day,
        'is_sustainable': breach_licensed_day is None,
        'required_daily_discharges_for_equilibrium': round(sustainable_daily_discharge, 1),
        'staffing_requirements_peak': {
            'child_care_staff': required_caregivers,
            'case_managers': required_case_managers,
            'mental_health_clinicians': required_clinicians,
            'medical_nurses': required_nurses
        }
    }
