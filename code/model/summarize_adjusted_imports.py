"""Generate summary dataframe with total base imports by country and year, including selected countries and 'Rest of World'."""

import pandas as pd

def summarize_adjusted_imports(cty_adjusted, selected_countries):
    
    exclude_cols = {'base_year', 'new_tariff_rate', 'effective_tariff_rate', 'ROW', 'I_COMMODITY'}
    exclude_keys = {'NAICS_4DIGIT', 'I_COMMODITY'}
    summary_list = []  # List to collect summary rows
    rest_of_world_list = []  # List to collect rest of world rows
    
    # Iterate through each country and its corresponding dataframe
    for country, df in cty_adjusted.items():
        if country not in exclude_keys:
            # Select only the numeric columns (years) excluding specified columns
            nominal_sum = df.drop(columns=exclude_cols, errors='ignore').select_dtypes(include=['float', 'int']).sum(axis=0)
            nominal_series = pd.Series(nominal_sum, name=country)
            
            if country in selected_countries.values():
                summary_list.append(nominal_series)
            else:
                rest_of_world_list.append(nominal_series)
    
    # Concatenate all country summaries into a single dataframe
    adjusted_df = pd.concat(summary_list, axis=1).transpose()
    adjusted_df.index.name = 'Country'
    adjusted_df.columns.name = 'Year'
    
    # Summing Rest of World
    if rest_of_world_list:
        rest_of_world_df = pd.concat(rest_of_world_list, axis=1).transpose()
        rest_of_world_sum = rest_of_world_df.sum(axis=0)
        adjusted_df.loc['Rest of World:'] = rest_of_world_sum

    # Add Total summary row
    adjusted_df.loc['Total'] = adjusted_df.sum(axis=0)
    
    # Add Total summary column
    adjusted_df['Total'] = adjusted_df.sum(axis=1)

    return adjusted_df
