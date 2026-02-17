"""
Create country-specific import DataFrames and populate the first column
with values from import_matrix.
"""

import pandas as pd
import numpy as np
import logging

#------------- Calculating base Nominal Imports ------------------------
def base_nom_imports(import_matrix_dict, cty_pctchange, tariff_rate_dict, forecast_period, cmac_imports, nipa_sectors, data_year):

    global cty_nominal
        
    # Step 1: Create Independent Copies
    cty_nominal = {key: df.copy() for key, df in cty_pctchange.items()}  # Deep copy
    import_matrix = import_matrix_dict.copy()[0]
    import_matrix = import_matrix.drop(columns=['NAICS_4DIGIT'], axis=1)
    import_matrix.set_index('I_COMMODITY', inplace=True)
     
    # Reset all values to zero but preserve the structure
    for key, df in cty_nominal.items():
        df.iloc[:, :] = 0  

    # Step 2: Fill in DataFrames (Merge Once Per Country)
    for country in import_matrix.columns:
        if country in cty_nominal:
            # Merge all required columns in one operation
            cty_nominal[country] = (
                cty_nominal[country]
                .merge(import_matrix[country].rename('base_year'), on='I_COMMODITY', how='left')
                .merge(
                    tariff_rate_dict['tariff_new_rates'][['I_COMMODITY', country]].rename(columns={country: 'new_tariff_rate'}),
                    on='I_COMMODITY',
                    how='left'
                )
                .merge(
                    tariff_rate_dict['tariff_effective_rates'][['I_COMMODITY', country]].rename(columns={country: 'effective_tariff_rate'}),
                    on='I_COMMODITY',
                    how='left'
                )
                .fillna(0)
            )

    # Step 3: Project base Nominal Imports 
    for key, df in cty_nominal.items():
        if key in cty_nominal and key != 'NAICS_4DIGIT':
            for year in forecast_period:    
                
                df['hts10'] = df['I_COMMODITY'].str[:10]
                
                # grow out imports using CMAC growth rates by NIPA category
                for nipa_cat, hs_set in nipa_sectors.items():
                    # find growth rate for year and NIPA sector
                    current_year_value = cmac_imports.loc[cmac_imports['YEAR'] == year, nipa_cat].values[0]
                    base_year_value = cmac_imports.loc[cmac_imports['YEAR'] == data_year, nipa_cat].values[0]
                    perc_change = (current_year_value / base_year_value - 1) * 100

                    if nipa_cat == 'mgoth':
                        perc_change_oth = perc_change

                    # apply to all rows in df where I_COMMODITY starts with item found in code_set
                    mask = df['hts10'].isin(hs_set)
                    df.loc[mask, str(year)] = df.loc[mask, 'base_year'] * (1 + perc_change/100) 
                
                unmatched_mask = ~df['hts10'].isin(set().union(*nipa_sectors.values()))
                df.loc[unmatched_mask, str(year)] = df.loc[unmatched_mask, 'base_year'] * (1 + perc_change_oth/100) 
                
                df.drop(columns=['hts10'], inplace=True)
                
        else:
            logging.info(f"Key {key} skipped in base_nom_imports calculation.")

    return cty_nominal