"""Calculate total revenue by summing raw revenue and lost revenue."""

def total_raw(cty_revenue, cty_lost_revenue):
        
    exclude_cols = {'base_year', 'new_tariff_rate', 'effective_tariff_rate', 'ROW', 'I_COMMODITY'}
    exclude_keys = {'NAICS_4DIGIT', 'I_COMMODITY'}

    # Shallow copy instead of deep copy
    cty_total_rev_raw = {key: df.copy(deep=True) for key, df in cty_lost_revenue.items() if key not in exclude_keys}

    for key, df in cty_total_rev_raw.items():
        # Select columns to process once
        cols_to_process = df.columns.difference(exclude_cols)

        # Vectorized summation without loops
        new_revenue = cty_revenue[key][cols_to_process].copy()
        lost_revenue = cty_lost_revenue[key][cols_to_process].copy()

        # Element-wise addition
        df.loc[:, cols_to_process] = new_revenue.add(lost_revenue, axis=0)

    return cty_total_rev_raw
