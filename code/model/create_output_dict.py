""" 
Create disctionary of summary dataframes for output
"""

def create_output_dict(nominal_df, adjusted_df, summary_df, tariff_dict, choose_sector_elas, boehm_elas):

    # Create a new dataframe that calculates the implied percentage decline in imports for each country and for each year
    implied_decline_pct = (nominal_df - adjusted_df) / nominal_df
    implied_decline_pct = implied_decline_pct * 100

    # Create dictionary and store dataframes
    data_summary_dict = {
        'fy_revenue_summary': summary_df,
        'cy_implied_import_decline_pct': implied_decline_pct,
        'cy_base_nominal_imports': nominal_df,
        'cy_adjusted_nominal_imports': adjusted_df,
        'int_tariff_rates': tariff_dict['tariff_new_rates'],
        'int_effective_rates': tariff_dict['tariff_effective_rates'],
        'int_gross_prices': tariff_dict['gross_prices_matrix'],
        'int_sector_elasticities': choose_sector_elas,
        'int_boehm_elas_path': boehm_elas,
    }

    return data_summary_dict