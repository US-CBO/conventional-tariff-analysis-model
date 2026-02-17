"""Generate summary dataframe with total revenue by country and year, including selected countries and 'Rest of World'."""

import pandas as pd

def summarize_revenue(final_est, selected_countries, actuals, data_year, forecast_period):
    
    exclude_cols = {'base_year', 'new_tariff_rate', 'effective_tariff_rate', 'ROW', 'I_COMMODITY'}
    exclude_keys = {'NAICS_4DIGIT', 'I_COMMODITY'}
    summary_list = []  # List to collect summary rows
    rest_of_world_list = []  # List to collect rest of world rows
    
    # Iterate through each country and its corresponding dataframe
    for country, df in final_est.items():
        if country not in exclude_keys:
            # Select only the numeric columns (years) excluding specified columns
            revenue_sum = df.drop(columns=exclude_cols, errors='ignore').select_dtypes(include=['float', 'int']).sum(axis=0)
            country_series = pd.Series(revenue_sum, name=country)
            
            if country in selected_countries.values():
                summary_list.append(country_series)
            else:
                rest_of_world_list.append(country_series)
    
    # Concatenate all country summaries into a single dataframe
    summary_df = pd.concat(summary_list, axis=1).transpose()
    summary_df.index.name = 'Country'
    summary_df.columns.name = 'Year'
    
    # Summing Rest of World
    if rest_of_world_list:
        rest_of_world_df = pd.concat(rest_of_world_list, axis=1).transpose()
        rest_of_world_sum = rest_of_world_df.sum(axis=0)
        summary_df.loc['Rest of World:'] = rest_of_world_sum

    # Add Total summary row
    summary_df.loc['Total'] = summary_df.sum(axis=0)
    
    # Add Total summary column
    summary_df[f'{data_year+2}-{forecast_period[-1]} Total'] = summary_df.sum(axis=1, numeric_only=True)

    # Create column for actuals
    for year, data in actuals.items():
        summary_df[year] = '-'
        summary_df.at['Total', year] = data * (10**9)

    summary_df[f'{data_year+1}-{forecast_period[-1]} Total'] = '-'
    summary_df.at['Total', f'{data_year+1}-{forecast_period[-1]} Total'] = pd.to_numeric(summary_df.loc['Total'].drop(f'{data_year+2}-{forecast_period[-1]} Total'), errors='coerce').sum()

    # reorder columns
    ordered_columns = [str(year) for year in range(data_year + 1, forecast_period[-1]+1)] + [f'{data_year+1}-{forecast_period[-1]} Total', f'{data_year+2}-{forecast_period[-1]} Total']
    summary_df = summary_df[ordered_columns]

    return summary_df