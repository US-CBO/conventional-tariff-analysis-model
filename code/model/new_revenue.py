"""Calculate new revenue by multiplying adjusted imports with new tariff rate."""

def new_revenue(cty_adjusted):
    
    exclude_cols = {'base_year', 'new_tariff_rate', 'effective_tariff_rate', 'ROW', 'I_COMMODITY'}
    exclude_keys = {'NAICS_4DIGIT', 'I_COMMODITY'}

    # Shallow copy to save memory
    cty_revenue = {key: df.copy(deep=True) for key, df in cty_adjusted.items() if key not in exclude_keys}

    for key, df in cty_revenue.items():
        # Select columns to process once
        cols_to_process = df.columns.difference(exclude_cols)

        # Vectorized multiplication
        imports = df[cols_to_process].copy()
        new_tariff_rate = df['new_tariff_rate']
        
        # Perform element-wise multiplication
        df.loc[:, cols_to_process] = imports.multiply(new_tariff_rate, axis=0)
    
    return cty_revenue