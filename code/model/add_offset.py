"""Apply offset adjustment to revenue estimates."""

def add_offset(cty_total_rev_raw, offset, forecast_period):
    
    exclude_cols = {'base_year', 'new_tariff_rate', 'effective_tariff_rate', 'ROW', 'I_COMMODITY'}
    exclude_keys = {'NAICS_4DIGIT', 'I_COMMODITY'}

    final_est = {key: df.copy(deep=True) for key, df in cty_total_rev_raw.items() if key not in exclude_keys}

    # Convert offset to dictionary for fast lookup
    offset_dict = dict(zip(offset['Year'], offset['Offset']))

    for df in final_est.values():
        for year in forecast_period:
            offset_value = offset_dict[year]  # Extract offset value from dictionary

            if year in offset_dict:  # Ensure the year exists in offset_dict
                df[str(year)] *= (1 - offset_value)
            else:
                print(f"Warning: Year {year} not found in offset dictionary.")

            if year != forecast_period[0]:
                #convert to FY
                df[str(year)] = df[str(year - 1)] * 0.2976 + df[str(year)] * 0.7024
            else:
                df[str(year)] = df[str(year)] 
    
    for df in final_est.values():
        df.drop(columns=str(forecast_period[0]), inplace=True)

    return final_est