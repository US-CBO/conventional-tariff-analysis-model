"""Create matrices for new tariff rates (from tariff spec), effective tariff rates (base year ETR), and gross prices (perc increase in tariffs)"""

import pandas as pd

def generate_tariff_df(tariff_spec, import_matrix_dict, exporter_absorption):

    effective_rate_matrix = import_matrix_dict.copy()[1]
    import_matrix = import_matrix_dict.copy()[0]
    benchmark_imports = import_matrix.drop(columns=['tariff_group', '-'])#.set_index(['NAICS_4DIGIT', 'I_COMMODITY'], inplace=True)

    # ------------------------------- Tariffs and prices CALCUATIONS -------------------------------
    tariff_eff_rate = effective_rate_matrix.copy()
    tariff_df  = benchmark_imports.copy() 

    # Initialize tariff matrix with zeros
    # Vectorized initialization: set all country columns to zero at once
    country_cols = [col for col in tariff_df.columns if col not in ['NAICS_4DIGIT', 'I_COMMODITY', '-', 'tariff_group']]
    tariff_df[country_cols] = 0

    # scale down tariff rates by exporter_absorption
    tariff_spec['new_rate'] = tariff_spec['new_rate'] * (1 - exporter_absorption/100)

    update_matrix = tariff_spec.pivot(index='I_COMMODITY', columns='CTY_CODE', values='new_rate')

    tariff_df.set_index('I_COMMODITY', inplace=True)
    
    # Convert country columns to float to avoid dtype incompatibility
    numeric_cols = [col for col in tariff_df.columns if col not in ['NAICS_4DIGIT']]
    tariff_df[numeric_cols] = tariff_df[numeric_cols].astype(float)
    
    tariff_df.update(update_matrix)

    # Find numeric columns only (ie. the country codes only)
    numeric_cols = [col for col in tariff_df.columns if col not in ['NAICS_4DIGIT', 'I_COMMODITY']]

    # Reset the index if needed
    tariff_df = tariff_df.reset_index()
    # ********************************************************************************************************************************

    # Convert percentage strings to floats at the end
    tariff_df[numeric_cols] = tariff_df[numeric_cols] / 100

    # Drop unnecessary columns
    tariff_eff_rate = tariff_eff_rate.drop(columns=['-', 'NAICS_4DIGIT','tariff_group'])

    merged_rates = tariff_df.merge(tariff_eff_rate, on=['I_COMMODITY'], how='left', suffixes=('_new_rate', '_eff_rate'))
    
    # fill NA values of _eff_rate columns with Zeros
    # Vectorized fillna for all columns ending with '_eff_rate'
    eff_rate_cols = [col for col in merged_rates.columns if col.endswith('_eff_rate')]
    merged_rates[eff_rate_cols] = merged_rates[eff_rate_cols].fillna(0)
        
    # Identify columns for calculations
    exclude_cols = ['NAICS_4DIGIT', 'I_COMMODITY', 'index', '-', 'tariff_group']
    calc_cols = [col for col in tariff_df.columns if col not in exclude_cols]

    # Create all columns at once using dictionary comprehension
    new_columns = {
        col: ((1 + merged_rates[col + '_new_rate'] + merged_rates[col + '_eff_rate']) / 
            (1 + merged_rates[col + '_eff_rate']))
        for col in calc_cols
    }

    # Combine all new columns at once
    merged_rates = pd.concat([merged_rates, pd.DataFrame(new_columns)], axis=1)

    # Defragment the DataFrame
    merged_rates = merged_rates.copy()

    # Drop all columns ending in _new_rate and _eff_rate in one step for speed
    cols_to_drop = [col for col in merged_rates.columns if col.endswith('_new_rate') or col.endswith('_eff_rate')]
    merged_rates = merged_rates.drop(columns=cols_to_drop)

    tariff_dict = {
        'tariff_new_rates': tariff_df,
        'tariff_effective_rates': tariff_eff_rate.fillna(0),
        'gross_prices_matrix': merged_rates
    }

    return tariff_dict
