"""Split combined DataFrames into country-specific DataFrames."""

import pandas as pd

def country_split(df_dict, forecast_period):

    # Remove Country Total Row from each dataframe before starting
    # Remove 'Country Total' row from all dataframes in-place (fast, avoids loop overhead)
    for key, df in df_dict.items():
        df.drop(index='Country Total', inplace=True, errors='ignore')
        
    column_names = df_dict[str(forecast_period[0])].columns  # Get column names from the first matrix
    
    # Step 1: Set storage
    # Exclude 'I_COMMODITY' and 'NAICS_4DIGIT' from column names
    col_data = {col: [] for col in column_names if col != "I_COMMODITY"} 
    index_data = df_dict[str(forecast_period[0])]["I_COMMODITY"].values  # Extract index from first matrix
    
    # Step 2: Extract data for each column for all years
    for year in forecast_period:
        if str(year) not in df_dict:
            raise KeyError(f"Year {year} missing from df_dict")
        
        matrix = df_dict[str(year)]
        
        for col in column_names:
            if col != "I_COMMODITY":  # Skip index column
                col_data[col].append(matrix[col].values.reshape(-1)) 

    # Step 3: Convert col_data to DataFrames (years as columns, rows preserved)
    cty_pctchange = {
        col.replace("_pctdecline", ""): pd.DataFrame(
            {str(year): col_data[col][i] for i, year in enumerate(forecast_period)},
            index=index_data  # Set 'I_COMMODITY' as index
        )
        for col in col_data.keys()
    }

    # Step 4: Reset index name
    for df in cty_pctchange.values():
        df.index.name = "I_COMMODITY"

    # Step 5: delete NAICS_4 digit column from each dataframe
    for df in cty_pctchange.values():
        if 'NAICS_4DIGIT' in df.columns:
            df.drop(columns=['NAICS_4DIGIT'], inplace=True)
        # Fill na values with 0 
        df.fillna(0, inplace=True)

    
    # write to csv
    # cty_pctchange['2010'].to_csv(f"Output\INT_pctchange.csv")
    
    return cty_pctchange
