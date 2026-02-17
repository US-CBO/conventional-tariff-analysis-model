import pandas as pd
import pickle
import os

# Import functions
from code.model.batch_filter_hts_level                  import batch_filter_hts_level
from code.model.CES_time_path                           import CES_time_path
from code.model.aggregate_sectors                       import aggregate_sectors
from code.model.generate_tariff_df                      import generate_tariff_df
from code.model.country_split                           import country_split
from code.model.base_nom_imports                        import base_nom_imports
from code.model.adj_nom_imports                         import adj_nom_imports
from code.model.new_revenue                             import new_revenue
from code.model.lost_revenue                            import lost_revenue
from code.model.total_raw                               import total_raw
from code.model.add_offset                              import add_offset
from code.model.summarize_revenue                       import summarize_revenue
from code.model.summarize_base_imports                  import summarize_base_imports
from code.model.summarize_adjusted_imports              import summarize_adjusted_imports
from code.model.create_output_dict                      import create_output_dict
from code.model.print_final_output                      import *


# ------------------------------------------------------------------------------------------   

# Define the CTAM function that takes all required arguments
def CTAM(
        cd,
        all_countries, 
        select_tariff_specification, 
        data_year, 
        forecast_period, 
        output_extras, 
        scenario_name, 
        selected_countries,
        exporter_absorption,
        compliance_costs,
        actuals,
        input_files,
        multiprocessing
        ):
    
    # Load input files
    cmac_imports                = pd.read_csv(os.path.join(cd,'inputs', input_files['cmac_imports'][0], input_files['cmac_imports'][1]), dtype={'I_COMMODITY': str})
    hts_crosswalk               = pd.read_csv(os.path.join(cd,'inputs', input_files['hts_crosswalk'][0], input_files['hts_crosswalk'][1]), dtype={'hts10': str})
    sector_elas                 = pd.read_csv(os.path.join(cd,'inputs', input_files['sector_elas'][0], input_files['sector_elas'][1]))
    boehm_elas                  = pd.read_csv(os.path.join(cd,'inputs', input_files['boehm_elas'][0], input_files['boehm_elas'][1]))
    offset                      = pd.read_csv(os.path.join(cd,'inputs', input_files['offset'][0], input_files['offset'][1]))
    usmca_utilization_rates     = pd.read_csv(os.path.join(cd,'inputs', input_files['usmca_utilization_rates'][0], input_files['usmca_utilization_rates'][1]), dtype={'HTS': str})
    reimports                   = pd.read_csv(os.path.join(cd,'inputs', input_files['reimports'][0], input_files['reimports'][1]), dtype={'I_COMMODITY': str})
    
    nipa_sectors                =   {hts_crosswalk['cmac'].unique()[i]: set(
                                    hts_crosswalk[hts_crosswalk['cmac'] == hts_crosswalk['cmac'].unique()[i]]['hts10'].to_list()
                                    ) for i in range(len(hts_crosswalk['cmac'].unique()))}

    # Filter the HTS Level Data from the Census API
    filtered_hts_df             = batch_filter_hts_level(
        combined_data           = all_countries, 
        usmca_utilization_rates = usmca_utilization_rates,
        product_restriction     = reimports)

    # Add the NAICS codes to the data and pivot it to a wide dataframe
    naics_sector_con_value      = aggregate_sectors(
        filtered_hts_df, 
        crosswalk_df            = hts_crosswalk)

    # Generate the Tariff Rate Dictionary from the tariff specification
    tariff_rate_dict            = generate_tariff_df(
        tariff_spec             = select_tariff_specification, 
        import_matrix_dict      = naics_sector_con_value,
        exporter_absorption     = exporter_absorption)

    # CORE OF THE CES CALCULATIONS -- this pulls a few functions that multiprocess each year of the CES calculations
    print(" -- Running CBO Tariff Analysis Model -- ")
    time_path                   = CES_time_path(
        import_matrix_dict      = naics_sector_con_value, 
        tariff_spec             = select_tariff_specification,             
        tariff_rate_dict        = tariff_rate_dict,
        boehm_elas              = boehm_elas,
        choose_sector_elas      = sector_elas, 
        range                   = forecast_period,
        multiprocessing         = multiprocessing)

    # Split the CES results into a dictionary where each key is a country and the value is a dataframe of the CES results (hts code by year)
    country_change_dfs          = country_split(
        time_path, 
        forecast_period)

    # Calculate the base imports using January 2025 import projections
    base_dfs                    = base_nom_imports(
        import_matrix_dict      = naics_sector_con_value, 
        cty_pctchange           = country_change_dfs, 
        tariff_rate_dict        = tariff_rate_dict,
        forecast_period         = forecast_period,
        cmac_imports            = cmac_imports,
        nipa_sectors            = nipa_sectors,
        data_year               = data_year)

    # Calculate the adjusted imports, multiplying the base imports by the CES deltas
    adjusted_dfs                = adj_nom_imports(
        country_change_dfs, 
        base_dfs,
        exporter_absorption     = exporter_absorption,
        compliance_costs        = compliance_costs)

    # Calculate the new revenue generated from the tariff program
    raw_revenue_dfs             = new_revenue(
        cty_adjusted            = adjusted_dfs)

    # Calculate the revenue lost from existing tariff programs as a result of the import declines
    lost_revenue_dfs            = lost_revenue(
      cty_nominal               = base_dfs, 
      cty_adjusted              = adjusted_dfs, 
      cty_revenue               = raw_revenue_dfs)

    # Calculate the net revenue generated from the tariff program (new revenue - lost revenue)
    raw_total_dfs               = total_raw(
        raw_revenue_dfs,
        lost_revenue_dfs)

    # Add the JCT offset to the revenue calculations
    offset_dfs                  = add_offset(
        raw_total_dfs,
        offset                  = offset,
        forecast_period         = forecast_period)

    #--- Below functions are for summarizing the results of the CES calculations: --- 
    # Generate a summary of the revenue results
    revenue_dataframe           = summarize_revenue(
        final_est               = offset_dfs,
        selected_countries      = selected_countries,
        actuals                 = actuals,
        data_year               = data_year,
        forecast_period         = forecast_period)

    # Generate a summary of the base import results 
    base_import_summary         = summarize_base_imports(
        cty_nominal             = base_dfs, 
        selected_countries      = selected_countries)

    # Generate a summary of the adjusted import results 
    adjusted_import_summary     = summarize_adjusted_imports(
        cty_adjusted            = adjusted_dfs, 
        selected_countries      = selected_countries)

    # Combine intermediate and final results into a single dictionary
    results_summary_dict        = create_output_dict(
        nominal_df              = base_import_summary,
        adjusted_df             = adjusted_import_summary,
        summary_df              = revenue_dataframe,
        tariff_dict             = tariff_rate_dict,
        choose_sector_elas      = sector_elas,
        boehm_elas              = boehm_elas)

    # Print the final results dictionary to .csv files
    print_final_output(
        data_dict               = results_summary_dict,
        output_dir              = os.path.join(cd, "outputs", scenario_name), 
        country_names           = selected_countries)

    # Print intermediate results to .csv files (int_{...}.csv)
    if output_extras:
        print_final_output_int(
            data_dict           = results_summary_dict, 
            output_dir          = os.path.join(cd, "outputs", scenario_name))
    
    # Combine and pickle base and adjusted results
        trade_values = {'base':base_dfs}
        trade_values['adjusted'] = adjusted_dfs

        for n in ['base', 'adjusted']:
                trade_values[n] = {cty: 
                                   cty_df[cty_df['base_year'] != 0] 
                                   for cty, cty_df in trade_values[n].items()
                                   if 'base_year' in cty_df.columns}
        
        pickle_loc = os.path.join(cd, "outputs", scenario_name, scenario_name + "_detailed.pkl")
        with open(pickle_loc, 'wb') as pick:
            pickle.dump(trade_values, pick, pickle.HIGHEST_PROTOCOL)


