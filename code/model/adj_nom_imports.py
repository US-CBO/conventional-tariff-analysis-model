"""Adjust nominal imports based on projected percent change."""

def adj_nom_imports(cty_pctchange, cty_nominal, exporter_absorption, compliance_costs):
    
    exclude_cols = {'base_year', 'new_tariff_rate', 'effective_tariff_rate', 'ROW', 'I_COMMODITY'}
    exclude_keys = {'NAICS_4DIGIT', 'I_COMMODITY'}

    # Use shallow copy instead of deep copy
    cty_adjusted = {key: df.copy(deep=True) for key, df in cty_nominal.items() if key not in exclude_keys}

    for key, df in cty_adjusted.items():
        if 'I_COMMODITY' in df.columns:
            # Set index once at the start (faster than repeatedly setting it inside the loop)
            df.set_index('I_COMMODITY', inplace=True)

        # Select columns to process only once
        cols_to_process = df.columns.difference(exclude_cols)

        # Vectorized multiplication without loop
        percent_decline = cty_pctchange[key][cols_to_process].copy()
        nominal_imports = df[cols_to_process].copy();
        
        # Directly multiply and assign without intermediate copies
        df.loc[:, cols_to_process] = nominal_imports.multiply(1 + percent_decline, axis=0)


    # Reinflate tariff rates
    for key, df in cty_adjusted.items():
        if 'new_tariff_rate' in df.columns:
            df['new_tariff_rate'] = df['new_tariff_rate'] / (1 - exporter_absorption/100)

    # net out compliance costs
    for key in compliance_costs:
        if key in cty_adjusted:
            cty_adjusted[key]['new_tariff_rate'] = cty_adjusted[key]['new_tariff_rate'] - (compliance_costs[key]/100)

    return cty_adjusted
