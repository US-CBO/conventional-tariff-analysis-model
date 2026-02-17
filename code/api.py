
# pull in detailed HTS-10 by country data for 2024 to construct base for CES model
import pandas as pd
import requests
import os
import logging

def pull_data(cd, pull_date, year, api_key, new_data):
    """
    Pulls annual import data from the Census API and writes to CSV.
    Args:
        pull_date (str): Date suffix for output file (e.g. '2025-06-12')
        year_end (int): Last year of data to pull (inclusive)
        api_key (str): Census API key string (just the key, not 'key=...')
    Returns:
        pd.DataFrame: The combined DataFrame of all country totals
    """

    import_url = "https://api.census.gov/data/timeseries/intltrade/imports/"
    get = "?get="
    key = f"key={api_key}"

    # Write file to CSV
    base_dir = os.path.join(cd, "inputs", "base_imports")
    if not os.path.exists(base_dir):
        os.makedirs(base_dir)

    # Run API call
    if new_data:
        country_totals = api_call_country_annuals(year, import_url, get, key)

    output_path = os.path.join(base_dir, f"all_countries_{year}_CY_{pull_date}.csv")

    if new_data:
        country_totals.to_csv(output_path, index=False)

    logging.info(f"Using data vintage from {pull_date} for {year}.")
    country_totals = pd.read_csv(output_path, dtype={'I_COMMODITY': str,'CTY_CODE':str})

    return country_totals


def api_call_country_annuals(year, import_url, get, key):
    """
    Pulls HTS-10 imports by country for a single year
    """
    print(f"----- Pulling Annual Totals for Every HTS Code, for all Countries for {year}... ----- ")
    api_month = "12" 
    url = (
        import_url + "hs" + get +
        "I_COMMODITY,CTY_CODE,CTY_NAME,CON_VAL_YR,DUT_VAL_YR,CAL_DUT_YR&" +
        key + f"&YEAR={year}&MONTH={api_month}&COMM_LVL=HS10"
    )
    country_data = requests.get(url, verify=False)
    requests.packages.urllib3.disable_warnings()
    country_data_list = country_data.json()
    country_headers = country_data_list[0]
    country_df = pd.DataFrame(country_data_list, columns=country_headers)
    country_df = country_df.iloc[1:].reset_index(drop=True)
    print("Annual Granular Country Data Pulled.")
    return country_df
