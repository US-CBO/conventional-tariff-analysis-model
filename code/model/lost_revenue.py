"""Calculate lost revenue from existing tariff programs"""

def lost_revenue(cty_nominal, cty_adjusted, cty_revenue):
        
    exclude_cols = {'base_year', 'new_tariff_rate', 'effective_tariff_rate', 'ROW', 'I_COMMODITY'}
    exclude_keys = {'NAICS_4DIGIT', 'I_COMMODITY'}
    # Set index BEFORE copying to avoid alignment issues
    for dataset in [cty_revenue, cty_adjusted, cty_nominal]:
        for key, df in dataset.items():
            if key not in exclude_keys and 'I_COMMODITY' in df.columns:
                dataset[key] = df.set_index('I_COMMODITY', drop=False).copy()  # Deep copy after setting index

    # Create independent deep copies
    cty_lost_revenue = {key: df.copy() for key, df in cty_revenue.items() if key not in exclude_keys}

    for key, df in cty_lost_revenue.items():
        cols_to_process = df.columns.difference(exclude_cols)

        adjusted_imps = cty_adjusted[key][cols_to_process].copy()
        nominal_imps = cty_nominal[key][cols_to_process]

        # Make sure the indexes are aligned before subtraction
        if not adjusted_imps.index.equals(nominal_imps.index):
            adjusted_imps = adjusted_imps.reindex(nominal_imps.index)

        # Vectorized subtraction and multiplication
        diff = adjusted_imps.sub(nominal_imps, axis=0)
        df.loc[:, cols_to_process] = diff.mul(df['effective_tariff_rate'], axis=0)


    return cty_lost_revenue
