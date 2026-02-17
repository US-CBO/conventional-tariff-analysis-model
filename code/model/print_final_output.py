"""Print Excel and CSV output files."""

import pandas as pd
import os

main_subset = ['fy_revenue_summary', 'cy_base_nominal_imports', 'cy_adjusted_nominal_imports', 'cy_implied_import_decline_pct']

#---------------------------- Final Output Excel -------------------------------
def print_final_output_excel(data_dict, output_dir, filename, country_names):
    output_path = os.path.join(output_dir, f"{filename}_combined_results.xlsx")
    print(f"\nCreating Excel file '{output_path}'...")
    os.makedirs(output_dir, exist_ok=True)

    with pd.ExcelWriter(output_path) as writer:
        for sheet_name, data in data_dict.items():
            if sheet_name in main_subset:
                for name, code in country_names.items():
                    if code in data.index:
                        data.rename(index={code: name}, inplace=True)
                data.to_excel(writer, sheet_name=sheet_name, index=True, index_label="Country")

    print(f"Excel file '{output_path}' has been created successfully.")

#---------------------------- Intermediate Output to CSV -------------------------------
def print_final_output_int(data_dict, output_dir):
    print(f"\nWriting output to directory '{output_dir}'...")
    os.makedirs(output_dir, exist_ok=True)

    for sheet_name, data in data_dict.items():
        if sheet_name not in main_subset:
            output_path = os.path.join(output_dir, f"{sheet_name}.csv")
            data.to_csv(output_path, index=False)
            print(f"File '{output_path}' has been created successfully.")

#---------------------------- Final Output -------------------------------
def print_final_output(data_dict, output_dir, country_names):
    os.makedirs(output_dir, exist_ok=True)   

    for sheet_name, data in data_dict.items():
        if sheet_name in main_subset:
            for name, code in country_names.items():
                if code in data.index:
                        data.rename(index={code: name}, inplace=True)
            output_path = os.path.join(output_dir, f"{sheet_name}.csv")
            data.to_csv(output_path, index=True, index_label="Country")

    print(f"CSV files have been created successfully in directory '{output_dir}'.")