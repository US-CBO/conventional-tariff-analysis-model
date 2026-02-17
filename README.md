# **Conventional Tariff Analysis Model (CTAM)**

## Overview

The **Conventional Tariff Analysis Model (CTAM)** is a Python-based tool that pulls U.S. import data, processes tariff policy, and estimates changes in import flows and customs revenue resulting from those policies. This model is used in the agency’s conventional budgetary analysis of tariff policy changes and its estimates do not account for the economic feedback effects from those tariff policy changes.

The code and data in this repository allow users to replicate the *conventional revenue effects* presented in CBO’s November 20, 2025 [blog post](https://www.cbo.gov/publication/61877).

---

## How to Use This Repository

### Installation

#### 1. Install Anaconda

Download and install the Anaconda distribution of Python from Anaconda’s official  
[Installation page](https://docs.anaconda.com/anaconda/install/index.html).

#### 2. Download the Repository from GitHub

You have several options for obtaining the code and data:

- **Clone the repository** (requires `git`):
  ```bash
  git clone https://github.com/us-cbo/conventional-tariff-analysis-model.git
  ```

- **Fork and clone** ("fork" a copy of the repo to your GitHub account and then `clone`):
  ```bash
  git clone https://github.com/<your-GitHub-account-name>/conventional-tariff-analysis-model.git
  ```

- **Download as a ZIP file**:  
  If you do not have `git` installed, you can download a ZIP file containing the entire repository from GitHub and unzip it locally.

---

### Running the Program

1. Open **Anaconda Prompt** (available from the Windows Start menu) and navigate to the repository directory:
   ```bash
   cd path/to/your/copy/of/conventional-tariff-analysis-model
   ```

2. Create the virtual environment:
   ```bash
   conda env create -f environment.yaml
   ```

3. Activate the virtual environment:
   ```bash
   conda activate ctam_venv
   ```
   This ensures that the correct versions of all required packages are used.

4. Run the model:
   ```bash
   python run.py
   ```

5. When finished, deactivate the virtual environment:
   ```bash
   conda deactivate
   ```

---

## Reading the Outputs

The program generates `.csv` files summarizing the revenue and trade effects of the tariff policy. The outputs include:

- **`fy_revenue_summary.csv`**  
  Fiscal-year changes in customs revenue induced by the tariff policy.

- **`cy_implied_import_decline_pct.csv`**  
  Calendar-year percentage decline in imports attributable to the tariff policy.

- **`cy_base_nominal_imports.csv`**  
  Calendar-year series of baseline nominal imports.

- **`cy_adjusted_nominal_imports.csv`**  
  Calendar-year series of estimated nominal imports after tariff policy effects.

---

### Key Files and Directories

- **`run.py`**  
  Main entry point for running the model.

- **`code/`**  
  Core modules for downloading data, setting tariff specification, and running the model.
  - **`api.py`**: Downloads 2024 import data from the U.S. Census Bureau.
  - **`tariffs.py`**: Generates tariff specifications based on policies and interactions as of November 15, 2025.
  - **`CTAM.py`**: Calls a variety of functions to calculate counterfactual imports and revenue changes.

- **`code/model/`**  
  Contains the underlying functions used to calculate counterfactual imports and revenue effects.

- **`config/default.yaml`**  
  Default configuration file used for replication. Modifying this file may change results and will not reflect CBO’s official analysis.

- **`inputs/`**  
  Input data required for the model to run. The `inputs/base_data` directory contains the vintage of Census import data used in the November 20, 2025 analysis.

- **`outputs/`**  
  Directory where logs and generated output files are saved.

---

## Acknowledgements

CTAM development was led by **Austin Castellanos**. **Nicholas Abushacra** (formally of CBO), **Emma Uebelhor**, and **Griffin Young** contributed to model development and maintainence. **Daniel Fried**, **Peter Herman**, **Jack Lynch**, **Natalia Reyes**, and **Tyler Van Patten** assisted with CBO's analysis of tariff policy. The authors are grateful for valuable internal and external feedback during model development. 

---

## Questions

Questions about the code or data in this repository may be directed to CBO’s Office of Communications at  
**communications@cbo.gov**. CBO will respond to inquiries as its workload permits. 
