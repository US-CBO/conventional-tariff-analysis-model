"""
Optimized CES demand calculation using numba.
"""

import numpy as np
import pandas as pd
from numba import jit
import logging

@jit(nopython=True)
def optimized_ces_demand(bench, prices, elas):

    per_unit_bench = bench / np.sum(bench)
    c = np.sum(per_unit_bench * prices ** (1 - elas)) ** (1 / (1 - elas))
    x = per_unit_bench * (c / prices) ** elas
    return x

def CES_sector_aggregator(import_matrix_dict, tariff_dict, ftf_elasticity, ftd_elasticity, prod_elasticity, forcyear):
    """
    Optimized CES Sector Aggregator with vectorized operations and numba acceleration.
    """
    
    import_matrix = import_matrix_dict.copy()[0]
    
    
    # Number of products
    N = len(import_matrix['I_COMMODITY'])
    logging.info(f"{forcyear}: Number of Goods: {N}")

    # Number of sectors
    J = import_matrix['NAICS_4DIGIT'].nunique()
    logging.info(f"{forcyear}: Number of Sectors: {J}")
    
    # Number of regions
    exclude_cols = ['NAICS_4DIGIT', 'I_COMMODITY', '-', 'tariff_group']
    R = len(set(import_matrix.columns) - set(exclude_cols)) 
    logging.info(f"{forcyear}: Number of Regions (Countries): {R}")

    # Remove unnecessary columns and set the index to NAICS/HTS codes 
    benchmark_imports = import_matrix.drop(columns=['tariff_group', '-'])
    bench_df = benchmark_imports.copy()

    ftf_elas = ftf_elasticity
    prod_elas = prod_elasticity
    ftd_elas = ftd_elasticity

    # Benchmark Tradeflows 
    bench = benchmark_imports.copy()  # N by R matrix of trade flows 
    bench.drop(['NAICS_4DIGIT', 'I_COMMODITY'], axis=1, inplace=True)
    bench = bench.fillna(0)  # Replace NaN with 0
    bench = bench.to_numpy()  # Convert to numpy array 

    sector_bench_grouped = bench_df.copy().drop(['I_COMMODITY'], axis=1).groupby("NAICS_4DIGIT").sum(numeric_only=True)
    sector_bench_df = sector_bench_grouped.sum(axis=1)

    # Container quantities Pandas Version 
    product_quantity_df = bench_df.copy()*0
    product_quantity_df = product_quantity_df.drop(columns=['NAICS_4DIGIT','I_COMMODITY'])
    product_price_df =  pd.DataFrame(
        data=np.ones(N),
        index=import_matrix['I_COMMODITY'],
        columns=['product_price'])

    logging.info(f"{forcyear}: Product Quantity DF Shape: {product_quantity_df.shape}")
    logging.info(f"{forcyear}: Product Price DF Shape: {product_price_df.shape}")

    # Per-unit demands for each sector by product
    sector_quantity_df = pd.DataFrame(
        data=np.zeros((J, N)),
        index=import_matrix['NAICS_4DIGIT'].unique(),
        columns=import_matrix['I_COMMODITY']
    )

    logging.info(f"{forcyear}: Sector Quantity DF Shape: {sector_quantity_df.shape}")

    sector_price_df = pd.DataFrame(
        data=np.ones(J),
        index=import_matrix['NAICS_4DIGIT'].unique(),
        columns=['sector_price']
    )  
    
    import_quantity_df = pd.DataFrame(
        data=np.ones(J),
        index=import_matrix['NAICS_4DIGIT'].unique(),
        columns=['import_quantity']
    )

    gross_prices_df =  tariff_dict['gross_prices_matrix'].copy()
    gross_prices_df.drop(columns=['NAICS_4DIGIT', 'I_COMMODITY'], inplace=True)


    # ------------------------------- Tariffs and prices CALCUATIONS DONE ^^^^ -------------------------------
    
    # Add debug checks before loop
    logging.info(f"{forcyear}: NaN check before loop:")
    logging.info(f"{forcyear}: bench_df NaNs: {bench_df.isna().sum().sum()}")
    logging.info(f"{forcyear}: gross_prices_df NaNs: {gross_prices_df.isna().sum().sum()}")

    # Vectorized product-level calculations
    ftf_elas_vals = ftf_elas.set_index('I_COMMODITY')['NEW'].reindex(bench_df['I_COMMODITY']).to_numpy()
    bench_matrix = bench_df.drop(columns=['NAICS_4DIGIT', 'I_COMMODITY']).to_numpy()
    gross_prices_matrix = gross_prices_df.to_numpy()

    # Compute product quantities and prices in a vectorized manner
    # compute this by row of bench_matrix and gross_prices_matrix
    # Compute product quantities row-wise
    product_quantity_arr = np.zeros_like(bench_matrix)
    for i in range(bench_matrix.shape[0]):
        product_quantity_arr[i, :] = optimized_ces_demand(
            bench_matrix[i, :], gross_prices_matrix[i, :], ftf_elas_vals[i]
        )
    product_price_arr = np.einsum('nr,nr->n', product_quantity_arr, gross_prices_matrix)

    # Update DataFrames with results
    product_quantity_df.iloc[:, :] = product_quantity_arr
    product_price_df.iloc[:, 0] = product_price_arr

    logging.info(f"{forcyear}: Final NaN counts:")
    logging.info(f"{forcyear}: product_quantity_df NaNs: {product_quantity_df.isna().sum().sum()}")
    logging.info(f"{forcyear}: product_price_df NaNs: {product_price_df.isna().sum().sum()}")

    # Substitution among products n for each sector j in J
    unique_naics = import_matrix['NAICS_4DIGIT'].unique()

    # Convert DataFrame columns to numpy arrays for faster access
    naics_array = bench_df['NAICS_4DIGIT'].to_numpy()
    commodity_array = bench_df['I_COMMODITY'].to_numpy()
    bench_numeric_array = bench_df.select_dtypes(include=['number']).to_numpy()
    product_prices_array = product_price_df['product_price'].to_numpy()

    # Initialize numpy arrays for results
    sector_quantity_arr = np.zeros((len(unique_naics), bench_numeric_array.shape[0]))
    sector_price_arr = np.zeros(len(unique_naics))

    # Iterate over unique NAICS codes
    for j, k in enumerate(unique_naics):
        # Get indices for the current NAICS code
        naics_mask = naics_array == k
        naics_indices = np.where(naics_mask)[0]

        # Sum numeric columns for the current NAICS group
        my_bench = bench_numeric_array[naics_indices].sum(axis=1)

        # Get product prices for the current NAICS group
        my_prices = product_prices_array[naics_indices]

        # Perform operations (e.g., optimized_ces_demand)
        sector_quantity_arr[j, naics_indices] = optimized_ces_demand(
            my_bench, my_prices, prod_elas.loc[k, 'NEW']
        )
        sector_price_arr[j] = np.dot(sector_quantity_arr[j, naics_indices], my_prices)

    # Convert results back to DataFrames
    sector_quantity_df.iloc[:, :] = sector_quantity_arr
    sector_price_df.iloc[:, 0] = sector_price_arr

    price_nan_mask = np.isnan(sector_price_df)
    logging.info(f"{forcyear}: Number of NaNs in sector_price_df:{price_nan_mask.sum().sum()}")
    logging.info(f"{forcyear}: Sector Price DF Shape: {sector_price_df.shape}")

    # Foreign-domestic substitution for each sector j in J (vectorized)
    unique_naics = import_matrix['NAICS_4DIGIT'].unique()
    ftd_elas_vals = ftd_elas.loc[unique_naics, 'NEW'].values
    sector_bench_arr = sector_bench_df.values
    sector_price_arr = sector_price_df['sector_price'].values

    import_quantity_df['import_quantity'] = sector_bench_arr * sector_price_arr ** -ftd_elas_vals
    
    logging.info(f"{forcyear}: Import Quantity Shape: {import_quantity_df.shape}")
    nan_mask = np.isnan(import_quantity_df)
    #nan_locations = np.where(nan_mask)
    logging.info(f"{forcyear}: Number of NaNs in importqdf:{nan_mask.sum().sum()}")

    # Calculating demand
        # Get columns excluding special ones
    column_names = [col for col in import_matrix.columns 
                if col not in ['NAICS_4DIGIT', 'I_COMMODITY', '-', 'tariff_group']]

    # Convert DataFrames to arrays
    product_quantity_arr = product_quantity_df.to_numpy()
    sector_quantity_arr = sector_quantity_df.to_numpy()
    import_quantity_arr = import_quantity_df['import_quantity'].to_numpy()

    # Initialize result array
    q_arr = np.zeros((N, R))
    # Initialize result DataFrame
    q_df = pd.DataFrame(
        data=np.zeros((N, R)),
        index=import_matrix['I_COMMODITY'],
        columns=column_names
    )

    # Calculate using arrays
    # Vectorized calculation of q_arr
    # product_quantity_arr: (N, R)
    # sector_quantity_arr: (J, N)
    # import_quantity_arr: (J,)
    # We want: q_arr[n, r] = sum over j of (product_quantity_arr[n, r] * sector_quantity_arr[j, n] * import_quantity_arr[j])
    # This can be done by broadcasting and summing over axis 0 (j):

    # Expand dimensions for broadcasting
    pq = product_quantity_arr[np.newaxis, :, :]      # shape (1, N, R)
    sq = sector_quantity_arr[:, :, np.newaxis]       # shape (J, N, 1)
    iq = import_quantity_arr[:, np.newaxis, np.newaxis]  # shape (J, 1, 1)

    # Multiply and sum over sectors (j)
    q_arr = np.sum(pq * sq * iq, axis=0)  # shape (N, R)

    # Store result in DataFrame
    q_df.iloc[:,:] = q_arr
    
    # Make Q_DF index into a column 
    q_df.reset_index(inplace=True)

    # Add columns of Q_DF to the columns of bench_DF and aggregate to the sector level
    sector_changes = bench_df.copy().merge(q_df, how='left', left_on='I_COMMODITY', right_on ='I_COMMODITY', suffixes=('_bench', '_change'))

    # Add sum of all rows to the end of the dataframe and sum of all columns to the end of the dataframe - ignore NAICS_4DIGIT and I_COMMODITY columns 
    sector_changes.loc['Country Total'] = sector_changes.sum(axis=0, numeric_only=True)

    # calculate _change columns as difference between _change and _bench columns
    # Replace individual inserts with batch operation
    pctdecline_columns = {}
    for col in column_names:
        pctdecline_columns[col + '_pctdecline'] = (
            sector_changes[col + '_change'] / sector_changes[col + '_bench'] - 1
        )

    # Combine all new columns at once
    sector_changes = pd.concat(
        [sector_changes, pd.DataFrame(pctdecline_columns)], 
        axis=1
    )

    # Defragment the DataFrame
    sector_changes = sector_changes.copy()

    # Keep all the columns that are not _bench or _change
    sector_changes = sector_changes[[col for col in sector_changes.columns if '_bench' not in col and '_change' not in col]]

    return sector_changes