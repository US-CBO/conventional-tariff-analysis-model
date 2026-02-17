import os
import sys
import pandas as pd
import time
import logging
import datetime

from code.params    import get_params
from code.api       import pull_data
from code.tariffs   import generate_tariff_spec
from code.CTAM      import CTAM

#--------------Select config file here--------------#
config_name = 'default.yaml'                        #
#--------------Select config file here--------------#

def main():

    params = get_params(config_name=config_name)
    scenario_name = params['scenario_name']

    cd = os.path.dirname(os.path.abspath(__file__))

    if not os.path.exists(os.path.join(cd, "outputs", scenario_name, "logs")):
        os.makedirs(os.path.join(cd, "outputs", scenario_name, "logs"))

    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    log_file_path = os.path.join(cd, "outputs", scenario_name, "logs", f"log_{ts}.txt")
    os.environ["LOG_FILE"] = log_file_path

    logging.basicConfig(
        filename=log_file_path,
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        force=True
    )

    start_time = time.time() 
    start_datetime = datetime.datetime.now()  

    logging.info(f" -- API Pull Program Start Time: {start_datetime.strftime('%Y-%m-%d %H:%M:%S')} -- ")
    
    base_data = pull_data(
        cd                          = cd, 
        pull_date                   = params["pull_date"], 
        year                        = params["year"], 
        api_key                     = params["api_key"], 
        new_data                    = params["new_data"]
    )

    logging.info(f" -- Tariff Specification Generation Start Time: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} -- ")
    
    tariff_spec = generate_tariff_spec(
        cd                          = cd,
        base_data                   = base_data,
        reciprocals                 = params['reciprocals'],
        lists                       = params['lists'],
        rates                       = params['rates'],
        misc_params                 = params['misc_params'],
        scenario_name               = scenario_name,
        preset_tariff_spec          = params['preset_tariff_spec']
    )
    
    logging.info(f" -- CES Aggregator Program Start Time: {start_datetime.strftime('%Y-%m-%d %H:%M:%S')} -- ")
    
    CTAM(
        scenario_name               = scenario_name,
        cd                          = cd,
        all_countries               = base_data,
        select_tariff_specification = tariff_spec,
        data_year                   = params["year"],
        forecast_period             = params["ctam"]["forecast_period"],
        output_extras               = params["ctam"]["output_extras"],
        selected_countries          = params["ctam"]["selected_countries"],
        exporter_absorption         = params["ctam"]["exporter_absorption"],
        compliance_costs            = params["ctam"]["compliance_costs"],
        actuals                     = params["ctam"]["actuals"],
        input_files                 = params["ctam"]["input_files"],
        multiprocessing             = params["multiprocessing"]
    )

    end_time = time.time()
    runtime_minutes = round((end_time - start_time)/60, ndigits=1)
    print(f"--- Runtime: {runtime_minutes} minutes ---")

try:
    if __name__ == "__main__":
        main()
finally:
    if sys.exc_info()[0] is not None:
        print("Program terminated with an error")