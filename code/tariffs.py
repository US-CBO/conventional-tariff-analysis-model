"""Create tariff specification file base on inputs from config files plus stacking/interactions embedded in logic of this module."""

import pandas as pd
import re
import os
import logging

# Main function to generate tariff specification
def generate_tariff_spec(cd, base_data, reciprocals, lists, rates, misc_params, scenario_name, preset_tariff_spec=None):
    
    if preset_tariff_spec is not None:
        logging.info(f"Using preset tariff specification: {preset_tariff_spec}")
        all_countries = pd.read_csv(os.path.join(cd, "inputs", "tariff_specifications", preset_tariff_spec), dtype={'CTY_CODE': str, 'I_COMMODITY': str})
    else:
        all_countries = prep_base_data(base_data)
        hts_sets = read_csvs_and_make_sets(cd, lists, base_data)

        # order in which tariff functions are applied matters due to stacking/interactions
        tariff_functions = [
            set_recip_rates,
            set_autos_parts_rates,
            set_trucks_rates,
            set_camx_rates,
            set_alst_rates,
            set_brazil_rates,
            set_lumber_rates,
            set_china_rates,
            set_copper_rates,
            set_airplane_rates,
            set_eu_deal_rates,
            set_zero_minimum,
            set_usmca_compliance_rates
        ]

        for func in tariff_functions:
            all_countries = func(cd, all_countries, hts_sets, reciprocals, rates, misc_params)
        
        all_countries = all_countries[['CTY_CODE', 'I_COMMODITY', 'new_rate']]
        os.makedirs(os.path.join(cd, 'inputs', 'tariff_specifications'), exist_ok=True)
        all_countries.to_csv(os.path.join(cd, 'inputs', 'tariff_specifications', f'{scenario_name}_spec.csv'), index=False)
        logging.info(f"Tariff specification saved to {os.path.join(cd, 'inputs', 'tariff_specifications', f'{scenario_name}_spec.csv')}")
    return all_countries

# clean base data and create USMCA-compliant Canada and Mexico
def prep_base_data(base_data):
    all_countries = base_data.copy()
    
    all_countries = all_countries[all_countries['YEAR'] == 2024]  
    all_countries = all_countries[all_countries["CTY_CODE"].apply(lambda x: bool(re.match(r"^[1-9]\d{3}$", x)))]
    all_countries['new_rate'] = 0.0  
    all_countries['old_rate'] = all_countries['CAL_DUT_YR'] / all_countries['CON_VAL_YR'] * 100
    all_countries['old_rate'] = all_countries['old_rate'].fillna(0)

    for code in ["1220", "2010"]: # Create USMCA-compliant Canada and Mexico 
    
        mask = all_countries['CTY_CODE'] == code
        new_rows = all_countries[mask].copy()
        new_rows['CTY_CODE'] = str(int(code) + 1)
        new_rows['CAL_DUT_YR'] = 0
        new_rows['CON_VAL_YR'] = 0

        all_countries = pd.concat([all_countries, new_rows], ignore_index=True)
        
    return all_countries

# create sets from .csv lists and dynamically match prefixes
def make_set(df, col, base_data, expand=True):
    s = df[col].astype(str).str.replace(".", "", regex=False)
    
    if expand:
        lengths = s.str.len()
        all_codes = base_data['I_COMMODITY'].unique()
        
        expanded_codes = []
        for i, (code, length) in enumerate(zip(s, lengths)):
            if length < 10:
                prefix = code
                matches = [full_code for full_code in all_codes if full_code.startswith(prefix)]
                expanded_codes.extend(matches)
        
        if expanded_codes:
            s = pd.concat([s, pd.Series(expanded_codes)], ignore_index=True)
    
    return set(s)

def read_csvs_and_make_sets(cd, lists, base_data):
    dfs = {}
    for key, filename in lists.items():
        path = os.path.join(cd, "inputs", "hts_lists", filename)
        dfs[key] = pd.read_csv(path, dtype={'I_COMMODITY': str})

    sets = {}
    for key, df in dfs.items():
        sets[key] = make_set(df, 'I_COMMODITY', base_data)
    
    return sets
# --------------------------------------------------------------------------- #
# Tariff setting functions -------------------------------------------------- #
# --------------------------------------------------------------------------- #
eu_list = [ # country codes for EU27
    "4279", "4700", "4231", "4870", "4791", "4910", "4351", "4099", "4470", 
    "4050", "4840", "4370", "4190", "4759", "4490", "4510", "4239", "4730",
    "4210", "4550", "4850", "4359", "4792", "4330", "4710", "4010", "4280"
]

def set_recip_rates(cd, all_countries, hts_sets, reciprocals, rates, misc_params):
    print("Setting reciprocal rates...")
    
    country_recip_rates = pd.read_csv(os.path.join(cd, "inputs", "hts_lists",
                                     f'{reciprocals["country_rates"]}'),
                                        dtype={'country_code': str})
    
    # Create country_rate_dict for faster lookups
    country_rate_dict = dict(zip(country_recip_rates['country_code'], country_recip_rates['rate']))

    # Default rates based on country classification
    all_countries['new_rate'] = all_countries['CTY_CODE'].apply(
        lambda code: country_rate_dict.get(code, 0.0 if code in eu_list or code in ["1220", "2010", "1221", "2011"] else reciprocals['default_rate'])
    )

    # Capped rates for EU and Japan
    eu_mask = all_countries['CTY_CODE'].isin(eu_list)
    if eu_mask.any():
        # If old rate < capped_rate, set new rate so that old+new = capped_rate
        # If old rate > capped_rate, set new rate to 0
        eu_data = all_countries[eu_mask].copy()
        eu_data['old_rate'] = eu_data['CAL_DUT_YR'] / eu_data['CON_VAL_YR'] * 100
        eu_data['new_rate'] = rates['eu_capped_rate'] - eu_data['old_rate']
        eu_data.loc[eu_data['old_rate'] > rates['eu_capped_rate'], 'new_rate'] = 0
        eu_data['new_rate'] = eu_data['new_rate'].fillna(rates['eu_capped_rate'])
        
        # Create a mapping for updating rates
        rate_map = dict(zip(zip(eu_data['CTY_CODE'], eu_data['I_COMMODITY']), eu_data['new_rate']))

        # Apply the mapping
        all_countries.loc[eu_mask, 'new_rate'] = all_countries[eu_mask].apply(
            lambda row: rate_map.get((row['CTY_CODE'], row['I_COMMODITY']), row['new_rate']), 
            axis=1
        )

    jp_mask = all_countries['CTY_CODE'].isin(['5880'])
    if jp_mask.any():
        # If old rate < capped_rate, set new rate so that old+new = capped_rate
        # If old rate > capped_rate, set new rate to 0
        jp_data = all_countries[jp_mask].copy()
        jp_data['old_rate'] = jp_data['CAL_DUT_YR'] / jp_data['CON_VAL_YR'] * 100
        jp_data['new_rate'] = rates['jp_capped_rate'] - jp_data['old_rate']
        jp_data.loc[jp_data['old_rate'] > rates['jp_capped_rate'], 'new_rate'] = 0
        jp_data['new_rate'] = jp_data['new_rate'].fillna(rates['jp_capped_rate'])
        
        # Create a mapping for updating rates
        rate_map = dict(zip(zip(jp_data['CTY_CODE'], jp_data['I_COMMODITY']), jp_data['new_rate']))

        # Apply the mapping
        all_countries.loc[jp_mask, 'new_rate'] = all_countries[jp_mask].apply(
            lambda row: rate_map.get((row['CTY_CODE'], row['I_COMMODITY']), row['new_rate']), 
            axis=1
        )      

    # Exemptions
    annex_mask = all_countries['I_COMMODITY'].isin(hts_sets['annex_2'])
    all_countries.loc[annex_mask, 'new_rate'] = 0
    
    return all_countries

# --------------------------------------------------------------------------- #

def set_autos_parts_rates(cd, all_countries, hts_sets, reciprocals, rates, misc_params): 
    print("Setting autos and parts rates...")

    autos_mask = all_countries['I_COMMODITY'].isin(hts_sets['autos_232'])
    parts_mask = all_countries['I_COMMODITY'].isin(hts_sets['auto_parts_232'])

    # Set autos and parts rates (excluding Japan + EU + UK)
    all_countries.loc[autos_mask & ~(all_countries['CTY_CODE'].isin(['5880','4120'] + eu_list)), 'new_rate'] = rates['auto_rate']
    all_countries.loc[parts_mask & ~(all_countries['CTY_CODE'].isin(['5880','4120'] + eu_list)), 'new_rate'] = rates['auto_parts_rate']

    # UK autos and parts logic
    all_countries.loc[autos_mask & (all_countries['CTY_CODE'].isin(['4120'])), 'new_rate'] = rates['uk_autos_parts_rate']-all_countries['old_rate']
    all_countries.loc[parts_mask & (all_countries['CTY_CODE'].isin(['4120'])), 'new_rate'] = rates['uk_autos_parts_rate']-all_countries['old_rate']
    
    # Parts MSRP Rebate for US auto assemblers
    all_countries.loc[parts_mask, 'new_rate'] += misc_params['auto_parts_rebate']
    
    # USMCA-compliant CAMX rates account for US content: autos
    all_countries.loc[autos_mask & (all_countries['CTY_CODE'].isin(['1221'])) , 'new_rate'] = rates['auto_rate']*(1-misc_params['us_content_ca_autos'])
    all_countries.loc[autos_mask & (all_countries['CTY_CODE'].isin(['2011'])) , 'new_rate'] = rates['auto_rate']*(1-misc_params['us_content_mx_autos'])

    # USMCA_compliant CAMX  rates account for US content: parts (totally exempt until Commerce creates a process)
    all_countries.loc[parts_mask & (all_countries['CTY_CODE'].isin(['1221'])) , 'new_rate'] = 0
    all_countries.loc[parts_mask & (all_countries['CTY_CODE'].isin(['2011'])) , 'new_rate'] = 0

    return all_countries
    
# --------------------------------------------------------------------------- #

def set_trucks_rates(cd, all_countries, hts_sets, reciprocals, rates, misc_params):
    print("Setting trucks rates...")

    MHDV_nonbus_mask = all_countries['I_COMMODITY'].isin(hts_sets['trucks_nonbus_232'])
    MHDV_bus_mask = all_countries['I_COMMODITY'].isin(hts_sets['trucks_bus_232'])
    MHDVP_mask = all_countries['I_COMMODITY'].isin(hts_sets['trucks_parts_232'])
    parts_mask = all_countries['I_COMMODITY'].isin(hts_sets['auto_parts_232']) 

    # Set starting rates for all countries 
    all_countries.loc[MHDV_nonbus_mask, 'new_rate'] = rates['trucks_nonbus_rate']
    all_countries.loc[MHDV_bus_mask, 'new_rate'] = rates['trucks_bus_rate']
    
    all_countries.loc[MHDVP_mask & ~parts_mask & ~(all_countries['CTY_CODE'].isin(['1221','2011'])), 'new_rate'] = rates['auto_parts_rate']

    # MHDVP rebate for US MHDV assemblers
    all_countries.loc[MHDVP_mask & ~parts_mask, 'new_rate'] += misc_params['auto_parts_rebate']
    
    # USMCA-compliant non-bus deduction for US content 
    all_countries.loc[MHDV_nonbus_mask & (all_countries['CTY_CODE'].isin(['1221'])) , 'new_rate'] = rates['trucks_nonbus_rate']*(1-misc_params['us_content_ca_trucks'])
    all_countries.loc[MHDV_nonbus_mask & (all_countries['CTY_CODE'].isin(['2011'])) , 'new_rate'] = rates['trucks_nonbus_rate']*(1-misc_params['us_content_mx_trucks'])     

    return all_countries

# --------------------------------------------------------------------------- #

def set_camx_rates(cd, all_countries, hts_sets, reciprocals, rates, misc_params):
    print("Setting CAMX rates...")

    camx_mask = ~all_countries['I_COMMODITY'].isin(hts_sets['autos_232'].union(hts_sets['auto_parts_232']))
    all_countries.loc[camx_mask & (all_countries['CTY_CODE'] == "1220"), 'new_rate'] = rates['ca_base_rate']
    all_countries.loc[camx_mask & (all_countries['CTY_CODE'] == "2010"), 'new_rate'] = rates['mx_base_rate']

    energy_mask = all_countries['I_COMMODITY'].isin(hts_sets['ca_energy'])
    all_countries.loc[energy_mask & (all_countries['CTY_CODE'] == "1220"), 'new_rate'] = rates['ca_energy_rate']

    potash_mask = all_countries['I_COMMODITY'].str.startswith('28152000')
    all_countries.loc[potash_mask & (all_countries['CTY_CODE'].isin(["1220", "2010"])), 'new_rate'] = rates['camx_potash_rate']

    tomato_mask = all_countries['I_COMMODITY'].str.startswith('702002')
    all_countries.loc[tomato_mask & (all_countries['CTY_CODE'].isin(["2010", "2011"])), 'new_rate'] += rates['mx_tomato_rate']
    
    return all_countries

# --------------------------------------------------------------------------- #

def set_alst_rates(cd, all_countries, hts_sets, reciprocals, rates, misc_params): # exempting CAMX from these tariffs, plus UK getting special treatment
    print("Setting aluminum and steel rates...")

    alst_mask = all_countries['I_COMMODITY'].isin(hts_sets['alum_steel_232']) & ~all_countries['I_COMMODITY'].isin(hts_sets['auto_parts_232'])
    alstderiv_h_mask = all_countries['I_COMMODITY'].isin(hts_sets['alum_steel_deriv_232_high']) & ~all_countries['I_COMMODITY'].isin(hts_sets['auto_parts_232'])
    alstderiv_l_mask = all_countries['I_COMMODITY'].isin(hts_sets['alum_steel_deriv_232_low']) & ~all_countries['I_COMMODITY'].isin(hts_sets['auto_parts_232'])

    all_countries.loc[alst_mask & (~all_countries['CTY_CODE'].isin(["4120"])), 'new_rate'] = rates['alum_steel_rate']

    # Set alst rates for UK
    all_countries.loc[alst_mask & (all_countries['CTY_CODE'] == "4120"), 'new_rate'] = rates['uk_alum_steel_rate']

    # high bucket
    all_countries.loc[alstderiv_h_mask & (~all_countries['CTY_CODE'].isin(["4120"])), 'new_rate'] = (
        all_countries.loc[alstderiv_h_mask & (~all_countries['CTY_CODE'].isin(["4120"])), 'new_rate'] * (1 - misc_params['alum_steel_deriv_high_share']) 
        + rates['alum_steel_deriv_rate'] * (misc_params['alum_steel_deriv_high_share'])
    )

    all_countries.loc[alstderiv_h_mask & (all_countries['CTY_CODE'] == "4120"), 'new_rate'] = (
        all_countries.loc[alstderiv_h_mask & (all_countries['CTY_CODE'] == "4120"), 'new_rate'] * (1 - misc_params['alum_steel_deriv_high_share']) 
        + rates['uk_alum_steel_rate'] * misc_params['alum_steel_deriv_high_share']
    )

    # low bucket
    all_countries.loc[alstderiv_l_mask & (~all_countries['CTY_CODE'].isin(["4120"])), 'new_rate'] = (
        all_countries.loc[alstderiv_l_mask & (~all_countries['CTY_CODE'].isin(["4120"])), 'new_rate'] * (1 - misc_params['alum_steel_deriv_low_share']) 
        + rates['alum_steel_deriv_rate'] * (misc_params['alum_steel_deriv_low_share'])
    )

    all_countries.loc[alstderiv_l_mask & (all_countries['CTY_CODE'] == "4120"), 'new_rate'] = (
        all_countries.loc[alstderiv_l_mask & (all_countries['CTY_CODE'] == "4120"), 'new_rate'] * (1 - misc_params['alum_steel_deriv_low_share']) 
        + rates['uk_alum_steel_rate'] * misc_params['alum_steel_deriv_low_share']
    )

    # russia alum
    alum_only_mask = all_countries['I_COMMODITY'].isin(hts_sets['alum_steel_232'].union(hts_sets['alum_steel_deriv_232_high'], hts_sets['alum_steel_deriv_232_low'])) & all_countries['I_COMMODITY'].str.startswith('76')
    all_countries.loc[alum_only_mask & (all_countries['CTY_CODE'] == '4621'), 'new_rate'] = rates['ru_alum_rate']
    
    return all_countries

# --------------------------------------------------------------------------- #

def set_brazil_rates(cd, all_countries, hts_sets, reciprocals, rates, misc_params): 
    print("Setting Brazil rates...")
    
    # mask for HTS codes not in brazil_set
    brazil_mask = ~all_countries['I_COMMODITY'].isin(hts_sets['brazil_exemptions'].union(
        hts_sets['autos_232'], hts_sets['auto_parts_232'], hts_sets['alum_steel_232'], hts_sets['alum_steel_deriv_232_high'], hts_sets['alum_steel_deriv_232_low'], hts_sets['copper_deriv_232']))

    all_countries.loc[brazil_mask & (all_countries['CTY_CODE'] == "3510"), 'new_rate'] += rates['brazil_added_rate']
    
    return all_countries

# --------------------------------------------------------------------------- #

def set_lumber_rates(cd, all_countries, hts_sets, reciprocals, rates, misc_params): 
    print("Setting lumber and timber rates...")

    #wood
    wood_mask = all_countries['I_COMMODITY'].isin(hts_sets['wood_232'])
    all_countries.loc[wood_mask & (~all_countries['CTY_CODE'].isin(['4120'])), 'new_rate'] = rates['wood_rate']

    #upholstery
    upholstery_mask = all_countries['I_COMMODITY'].isin(hts_sets['upholstery_232'])
    all_countries.loc[upholstery_mask & (~all_countries['CTY_CODE'].isin(eu_list + ['5880','4120'])), 'new_rate'] = rates['upholstery_rate']

    #cabinets
    cabinets_mask = all_countries['I_COMMODITY'].isin(hts_sets['cabinets_232'])
    all_countries.loc[cabinets_mask & (~all_countries['CTY_CODE'].isin(eu_list + ['5880','4120'])), 'new_rate'] = rates['cabinets_rate']

    return all_countries

# --------------------------------------------------------------------------- #

def set_china_rates(cd, all_countries, hts_sets, reciprocals, rates, misc_params): 
    print("Setting China rates...")

    all_countries.loc[all_countries['CTY_CODE'] == '5700', 'new_rate'] += rates['china_added_rate']

    return all_countries

# --------------------------------------------------------------------------- #

def set_copper_rates(cd, all_countries, hts_sets, reciprocals, rates, misc_params): 
    print("Setting Copper rates...")

    copper_mask = all_countries['I_COMMODITY'].isin(hts_sets['copper_deriv_232'])
    all_countries.loc[copper_mask, 'new_rate'] = (all_countries.loc[copper_mask, 'new_rate'] * (1-misc_params['copper_deriv_share']) + 50 * misc_params['copper_deriv_share']) 

    return all_countries

# --------------------------------------------------------------------------- #

def set_airplane_rates(cd, all_countries, hts_sets, reciprocals, rates, misc_params): 
    print('Setting airplane rates...')

    airplane_mask = all_countries['I_COMMODITY'].isin(hts_sets['civil_aircraft'])
    all_countries.loc[airplane_mask & (all_countries['CTY_CODE'].isin(['5880','4120'] + eu_list)), 'new_rate'] *= misc_params['civil_aircraft_share']

    return all_countries

# --------------------------------------------------------------------------- #

def set_eu_deal_rates(cd, all_countries, hts_sets, reciprocals, rates, misc_params):
    print("Setting EU natural resources and pharma input rates...")

    eu_nat_resources_mask = all_countries['I_COMMODITY'].isin(hts_sets['eu_natural_resources'])
    pharma_inputs_mask = all_countries['I_COMMODITY'].isin(hts_sets['pharma_inputs'])

    all_countries.loc[eu_nat_resources_mask & (all_countries['CTY_CODE'].isin(eu_list)), 'new_rate'] = 0 
    all_countries.loc[pharma_inputs_mask & (all_countries['CTY_CODE'].isin(eu_list)), 'new_rate'] = 0 
   
    return all_countries

# --------------------------------------------------------------------------- #    

def set_zero_minimum(cd, all_countries, hts_sets, reciprocals, rates, misc_params): 
    print("Setting zero minimum...")
    all_countries['new_rate'] = all_countries['new_rate'].clip(lower=0)

    return all_countries

# --------------------------------------------------------------------------- #

def set_usmca_compliance_rates(cd, all_countries, hts_sets, reciprocals, rates, misc_params):
    print("Setting compliance rates...")
    
    ca_mask = all_countries['CTY_CODE'].isin(["1221"])
    all_countries.loc[ca_mask, 'new_rate'] += misc_params['ca_usmca_cost']

    mx_mask = all_countries['CTY_CODE'].isin(["2011"])
    all_countries.loc[mx_mask, 'new_rate'] += misc_params['mx_usmca_cost']

    return all_countries

# --------------------------------------------------------------------------- #


