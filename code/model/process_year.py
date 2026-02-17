"""
Process a single year's CES calculations
"""

from code.model.CES_sector_aggregator import CES_sector_aggregator

# Multiprocessing Function to Process Each Year's CES Calculation
def process_year(year, import_matrix_dict, tariff_rate_dict, f2f_elas_dict, prod_elas_dict, f2d_elas_dict):

    print(f'Working on conventional tariff calculations calculations for year: {year}')
    
    f2f_level_elas = f2f_elas_dict[str(year)]
    prod_level_elas = prod_elas_dict[str(year)]
    f2d_level_elas = f2d_elas_dict[str(year)]

    ces_time_path = CES_sector_aggregator(
        import_matrix_dict=import_matrix_dict,        
        tariff_dict=tariff_rate_dict,
        ftf_elasticity=f2f_level_elas,
        ftd_elasticity=f2d_level_elas,
        prod_elasticity=prod_level_elas,
        forcyear=year
        )
    
    print(f'Completed conventional tariff calculations calculations for year: {year}')
    return str(year), ces_time_path