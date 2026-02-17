import yaml
import os
import pandas as pd

def get_params(config_name=None):
	"""
	Reads parameters from default.yaml and returns them as a dictionary.
	Converts null api_key to "".
	Args:
		config_path (str): Optional path to config file. Defaults to config/default.yaml in project root.
	Returns:
		dict: Dictionary of parameters for use in other modules.
	"""
	
	# Default to config/default.yaml relative to this file
	base_dir = os.path.dirname(os.path.dirname((os.path.abspath(__file__))))
	
	if config_name is None:
		config_path = os.path.join(base_dir, "config", "default.yaml")
	else:
		config_path = os.path.join(base_dir, 'config', config_name)
	
	with open(config_path, "r") as f:
		config = yaml.safe_load(f)
	
	# Extract general params
	general = config.get("general", {})
	new_data = general.get("new_data", True)
	scenario_name = general.get('scenario_name')
	preset_tariff_spec = general.get('preset_tariff_spec', None)
	multiprocessing = general.get('multiprocessing', False)

    # Extract API params
	data = config.get("data", {})
	pull_date = data.get("pull_date", "")
	year = data.get("year", "")
	api_key = data.get("api_key")
	if api_key is None:
		api_key = ""
	
	# Extract tariff params
	tariffs = config.get("tariffs", {})
	reciprocals = tariffs.get("reciprocals", {})
	lists = tariffs.get("lists", {})
	rates = tariffs.get("rates", {})
	misc_params = tariffs.get("misc_params", {})
	
	# Extract CTAM params
	ctam = config.get("CTAM", {})
	data_year = ctam.get("data_year")
	forecast_end = ctam.get("forecast_end")
	output_extras = ctam.get("output_extras", False)
	selected_countries = ctam.get("selected_countries", [])
	exporter_absorption = ctam.get("exporter_absorption")
	actuals = ctam.get("actuals", {})

	input_files = ctam.get("input_files", {})

	compliance_costs = { 
		'1221': misc_params.get('ca_usmca_cost',0), # USMCA Canada
		'2011': misc_params.get('mx_usmca_cost',0) # USMCA Mexico
	}

	forecast_period = range(year + 1, forecast_end + 1)  

	# Return all parameters, including CTAM
	return {
		"pull_date": pull_date,
		"year": year,
		"api_key": api_key,
		"new_data": new_data,
		"preset_tariff_spec": preset_tariff_spec,
		"multiprocessing": multiprocessing,
		"reciprocals": reciprocals,
		"lists": lists,
		"rates": rates,
		"misc_params": misc_params,
		"scenario_name": scenario_name,
		"ctam": {
			"data_year": data_year,
			"forecast_period": forecast_period,
			"output_extras": output_extras,
			"selected_countries": selected_countries,
			"exporter_absorption": exporter_absorption,
			"compliance_costs": compliance_costs,
			"actuals": actuals,
			"input_files": input_files
		}
	}

