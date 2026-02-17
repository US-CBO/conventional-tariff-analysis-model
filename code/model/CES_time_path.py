"""Run CES code for each year of forecast window varying elasticities based on Boehm path."""

import os
import logging
import multiprocessing as mp
from functools import partial
from code.model.process_year import process_year


#-------------- Use CES Code (with Boehm Elasticities) to generate 10-yr import path-----
def CES_time_path(import_matrix_dict, tariff_rate_dict, tariff_spec, boehm_elas, choose_sector_elas, range, multiprocessing=False):
    
    # Generate a Boehm Elasticity Path where the terminal value is normalized to 1 in t+10
    boehm_elas["final_path"] = boehm_elas["final_path"]*(1/(boehm_elas.loc[boehm_elas["Year"] == range[0] + 10, "final_path"].values[0]))

    prod_elas = choose_sector_elas.loc[:, ('NAICS_4DIGIT', 'NEW')]
    # Create a crosswalk for sector elasticities
    prod_elas_crosswalk_df = import_matrix_dict[0][['NAICS_4DIGIT', 'I_COMMODITY']].copy().drop_duplicates().astype(str)

    # Combine Sector Elasticities with import_matrix 
    prod_elas_crosswalk_df = prod_elas_crosswalk_df.merge(prod_elas.astype(str), on='NAICS_4DIGIT', how='left')    
    prod_elas_crosswalk_df['NEW'] = prod_elas_crosswalk_df['NEW'].fillna(prod_elas['NEW'].mean()) # TBD FILLING IN THE NA VALUES WITH THE MEAN OF THE ELASTICITIES
    prod_elas_crosswalk_df['NEW'] = prod_elas_crosswalk_df['NEW'].astype(float)

    # Generate Foreign to Foreign elasticities crosswalk ( N PRODUCTS LONG )
    f2f_elas_crosswalk_df = prod_elas_crosswalk_df.copy()

    # Generate Sector-Level elasticity crosswalk (J SECTORS LONG )
    # Aggregate to NAICS_4DIGIT level by taking the first value of "NEW" for each sector 
    sector_elas_crosswalk_df = prod_elas_crosswalk_df.groupby('NAICS_4DIGIT').first()
    sector_elas_crosswalk_df = sector_elas_crosswalk_df.drop(columns=['I_COMMODITY'], axis=1)

    # Generate Foreign to Domestic Elasticities Crosswalk  (J SECTORS LONG )
    f2d_elas_crosswalk_df = sector_elas_crosswalk_df.copy()
    
    # Prepare the elasticity dictionaries as before
    prod_elas_dict = {}
    f2f_elas_dict = {}
    f2d_elas_dict = {}

    for year in range:
        boehm_scalar = boehm_elas.loc[boehm_elas["Year"] == year, "final_path"].values[0] 
        f2f_elas_dict[str(year)] = f2f_elas_crosswalk_df.copy()
        f2d_elas_dict[str(year)] = f2d_elas_crosswalk_df.copy()
        prod_elas_dict[str(year)] = sector_elas_crosswalk_df.copy()        
                
        # Adjust for Boehm Time Path
        f2f_elas_dict[str(year)]["NEW"] = f2f_elas_dict[str(year)]["NEW"]*boehm_scalar
        prod_elas_dict[str(year)] = prod_elas_dict[str(year)]*boehm_scalar
        f2d_elas_dict[str(year)] = f2d_elas_dict[str(year)]*boehm_scalar

        # ADJUST MAGNITUDE FOR NESTING LEVELS
        f2f_elas_dict[str(year)]["NEW"] = f2f_elas_dict[str(year)]["NEW"]/(1.0)
        prod_elas_dict[str(year)] = prod_elas_dict[str(year)]/(1.5)
        f2d_elas_dict[str(year)] = f2d_elas_dict[str(year)]/(2.0)
        
    # Set up the pool and parallel processing
    
    num_cores = min((60, mp.cpu_count() - 1)) # Leave one core free, up to max of 60 cores
    pool = mp.Pool(processes=num_cores, initializer=_init_child_logging)
        
        # Prepare the partial function with fixed arguments
    process_year_partial = partial(
        process_year,
        import_matrix_dict = import_matrix_dict,
        tariff_rate_dict = tariff_rate_dict,
        f2f_elas_dict = f2f_elas_dict,
        prod_elas_dict = prod_elas_dict,
        f2d_elas_dict = f2d_elas_dict
        )
    
    if multiprocessing:    
        # Run the calculations in parallel
        results = pool.map(process_year_partial, range)
    else:
        results = [process_year_partial(year) for year in range]
    
    # Close the pool
    pool.close()
    pool.join()
    
    # Convert results to dictionary
    time_path_dict = dict(results)
    
    return time_path_dict

def _init_child_logging():
    """Initializer to configure logging inside child processes to write to the same file.
    """
    try:
        log_path = os.environ.get("LOG_FILE")
        if log_path:
            logging.basicConfig(
                filename=log_path,
                level=logging.INFO,
                format="%(asctime)s - %(levelname)s - %(message)s",
                filemode="a",
                force=True,
            )
    except Exception:
        pass
