"""
Prepares U.S. Census Bureau data for CES model
"""

import re
import pandas as pd
import logging
from code.model.create_usmca import create_usmca

def batch_filter_hts_level(combined_data, usmca_utilization_rates, product_restriction):
    
    print("Filtering HTS Level Data...")
    # Filter by product restriction
    mask = ~combined_data["I_COMMODITY"].isin(product_restriction["I_COMMODITY"])
    filtered_data = combined_data[mask]

    # Convert CTY_CODE and I_COMMODITY to string for consistency
    combined_data["CTY_CODE"] = combined_data["CTY_CODE"].astype(str)
    combined_data["I_COMMODITY"] = combined_data["I_COMMODITY"].astype(str)
    
    # Filter result to include only rows where CTY_CODE is four digits or "-"
    filtered_results = filtered_data[filtered_data["CTY_CODE"].apply(lambda x: bool(re.match(r"^[1-9]\d{3}$|^-$", x)))]

    # Get matching commodities from filtered_results and world_total_rows
    world_total_rows = filtered_data[
        (filtered_data["CTY_CODE"] == "-")
    ]

    filtered_results = create_usmca(trade_df=filtered_results, shares=usmca_utilization_rates)

    filtered_results = pd.concat([filtered_results, world_total_rows], ignore_index=True)
    
    # Delete any duplicate rows and print how many were deleted
    logging.info(f"Number of duplicate rows filtered out of data: {filtered_results.duplicated().sum(axis=0)}")
    filtered_results = filtered_results.drop_duplicates()

    print("HTS Level Data Filtered.")

    return filtered_results