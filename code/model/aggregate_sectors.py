"""
Aggregates filtered granular data to the NAICS level using the crosswalk data.
"""

import pandas as pd
import numpy as np
import logging

def aggregate_sectors(filtered_granular_data, crosswalk_df):

    naics_append = (
    filtered_granular_data
    .merge(crosswalk_df[['hts10', 'naics']].astype(str), 
           left_on='I_COMMODITY', 
           right_on='hts10', 
           how='left')
    .drop(columns=['hts10'], axis=1)  # Drop hts10 since it's redundant
    .fillna({'naics': '9900'})  # Fill missing NAICS values with '9900'
)
        
    naics_append = naics_append.rename(columns={'naics': 'NAICS'})

    naics_append['NAICS_4DIGIT'] = naics_append['NAICS'].str[:4]

    # Print and remove rows where and CTY_CODE is "-" and there is a duplicate row
    naics_append = naics_append[~((naics_append.duplicated()))]
    logging.info(f"Number of POST CROSSWALK MERGE DUPLICATE  values: {naics_append.duplicated().sum(axis=0)}")

    naics_append = naics_append[['CTY_CODE', 'NAICS_4DIGIT','I_COMMODITY', 'CON_VAL_YR', 'DUT_VAL_YR','CAL_DUT_YR']]

    # TBD THIS REMOVES THE DATA FOR EVERYTHING OTHER THAN CON_VAL_YR
    to_pivot_wider = naics_append[["CTY_CODE","NAICS_4DIGIT","I_COMMODITY", "CON_VAL_YR"]]

    to_pivot_wider_caldut = naics_append[["CTY_CODE","NAICS_4DIGIT","I_COMMODITY", "CAL_DUT_YR"]]

    to_pivot_wider_dutval = naics_append[["CTY_CODE","NAICS_4DIGIT","I_COMMODITY", "DUT_VAL_YR"]]

    wide_data = to_pivot_wider.pivot_table( # import value
                values='CON_VAL_YR',
                index=['NAICS_4DIGIT','I_COMMODITY'],  # Keep NAICS as rows
                columns=['CTY_CODE'],    # Convert CTY_CODE to columns
                aggfunc='sum'          # Sum values if duplicates exist
            ).reset_index()

    wide_data_caldut = to_pivot_wider_caldut.pivot_table( # duty calculated / paid
                values='CAL_DUT_YR',
                index=['NAICS_4DIGIT','I_COMMODITY'],  # Keep NAICS as rows
                columns=['CTY_CODE'],    # Convert CTY_CODE to columns
                aggfunc='sum'          # Sum values if duplicates exist
            ).reset_index()

    wide_data_dutval = to_pivot_wider_dutval.pivot_table(
                values='DUT_VAL_YR',
                index=['NAICS_4DIGIT','I_COMMODITY'],  # Keep NAICS as rows
                columns=['CTY_CODE'],    # Convert CTY_CODE to columns
                aggfunc='sum'          # Sum values if duplicates exist
            ).reset_index()
    
    # Calculate tariff_group total 
        # Get columns that exist in tariff_spec CTY_CODE
    matching_cols = [col for col in wide_data.columns 
                    if col in naics_append['CTY_CODE'].values and col not in ['-']]
    
        # Sum matching columns to create tariff_group
    wide_data['tariff_group'] = wide_data[matching_cols].sum(axis=1)

    wide_data_caldut['tariff_group'] = wide_data_caldut[matching_cols].sum(axis=1)  

    wide_data_dutval['tariff_group'] = wide_data_dutval[matching_cols].sum(axis=1)

    # Calculate the ROW_total
    wide_data["ROW"] = wide_data["-"] - wide_data["tariff_group"]

    wide_data_caldut["ROW"] = wide_data_caldut["-"] - wide_data_caldut["tariff_group"]

    wide_data_dutval["ROW"] = wide_data_dutval["-"] - wide_data_dutval["tariff_group"]

    # Calculate Effective Rate Matrix: 
    # First copy the ID columns
    wide_data_eff_rate = wide_data_caldut[['NAICS_4DIGIT', 'I_COMMODITY']].copy()
    
    # Get numeric columns excluding ID columns
    numeric_cols = wide_data_caldut.select_dtypes(include=['float64', 'int64']).columns
    numeric_cols = numeric_cols.intersection(wide_data_dutval.columns)

    # Perform division for matching numeric columns and join with ID columns
    rate_calcs = wide_data_caldut[numeric_cols].div(wide_data_dutval[numeric_cols])

    # Combine all columns at once using pd.concat
    wide_data_eff_rate = pd.concat([
        wide_data_eff_rate, 
        rate_calcs
    ], axis=1)

    # Optional: Handle inf/nan values if needed
    wide_data_eff_rate = wide_data_eff_rate.replace([np.inf, -np.inf], 0)
    
    # Fill NA's in Wide Data with 0's 
    wide_data = wide_data.fillna(0)
    wide_data_eff_rate= wide_data_eff_rate.fillna(0)

    # ---- Delete rows with all 0 values
    # Define columns to exclude
    exclude_cols = ['NAICS_4DIGIT', 'I_COMMODITY', '-', 'tariff_group']

    # Get columns to check (all except excluded ones)
    columns_to_check = [col for col in wide_data.columns if col not in exclude_cols]
    
    # Create mask for rows with non-zero values
    non_zero_mask = ~wide_data[columns_to_check].eq(0).all(axis=1)
    num_rows_deleted = len(wide_data[wide_data[columns_to_check].eq(0).all(axis=1)])
    logging.info(f"Number of rows with all zero values deleted: {num_rows_deleted}")
    
    # Create mask for rows with non-zero values
    non_zero_mask_eff_rate = ~wide_data_eff_rate[columns_to_check].eq(0).all(axis=1)
    num_rows_deleted = len(wide_data_eff_rate[wide_data_eff_rate[columns_to_check].eq(0).all(axis=1)])
    logging.info(f"Number of rows with all zero values deleted (EFF RATE DF): {num_rows_deleted}")

    # Filter dataframe
    wide_data = wide_data[non_zero_mask]
    wide_data_eff_rate = wide_data_eff_rate[non_zero_mask_eff_rate]

    # Reset index
    wide_data = wide_data.reset_index(drop=True)
    
    # Reset index
    wide_data_eff_rate = wide_data_eff_rate.reset_index(drop=True)
 
    return [wide_data, wide_data_eff_rate]