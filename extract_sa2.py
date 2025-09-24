import pandas as pd
import numpy as np

def extract_sa2_population_data():
    """Extract SA2 population data from the ABS Excel file"""

    file_path = "32180DS0003_2001-24.xlsx"

    print("=== EXTRACTING SA2 POPULATION DATA ===")

    # Read the data with skip_rows=6 based on our analysis
    df = pd.read_excel(file_path, sheet_name='Table 1', skiprows=6)

    print(f"Shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")

    # The years should be in the 'no.' columns
    # Let's inspect what these columns actually represent

    # Let's also check what the actual column structure looks like
    # by reading the header rows separately
    header_df = pd.read_excel(file_path, sheet_name='Table 1', skiprows=5, nrows=1)
    print(f"\nHeader row: {list(header_df.columns)}")

    # Try reading with a multi-level header
    df_multiheader = pd.read_excel(file_path, sheet_name='Table 1', skiprows=5, nrows=2)
    print(f"\nMulti-header structure:")
    for i, row in df_multiheader.iterrows():
        print(f"Row {i}: {row.tolist()}")

    return df

def identify_year_columns(df):
    """Identify which columns correspond to which years"""

    print("\n=== IDENTIFYING YEAR COLUMNS ===")

    # Based on ABS convention, the data typically goes from 2001 to 2024
    # The 'no.' columns likely represent years in chronological order

    # Get the 'no.' columns
    no_columns = [col for col in df.columns if 'no.' in str(col)]
    print(f"Found 'no.' columns: {no_columns}")

    # Create a mapping assuming they go from 2001-2024
    # We want 2021-2024, which would be the last 4 columns
    year_mapping = {}

    if len(no_columns) >= 4:
        # Get the last 4 columns for 2021-2024
        recent_cols = no_columns[-4:]
        years = [2021, 2022, 2023, 2024]

        for i, year in enumerate(years):
            if i < len(recent_cols):
                year_mapping[year] = recent_cols[i]

    print(f"Year mapping: {year_mapping}")

    return year_mapping

def clean_and_structure_data(df, year_mapping):
    """Clean and structure the population data"""

    print("\n=== CLEANING AND STRUCTURING DATA ===")

    # Key columns we need
    sa2_code_col = 'SA2 code'
    sa2_name_col = 'SA2 name'

    if sa2_code_col not in df.columns:
        print(f"SA2 code column not found. Available columns: {list(df.columns)}")
        return None

    # Create clean dataset
    columns_to_keep = [sa2_code_col, sa2_name_col] + list(year_mapping.values())
    clean_data = df[columns_to_keep].copy()

    # Rename year columns
    rename_dict = {v: k for k, v in year_mapping.items()}
    clean_data = clean_data.rename(columns=rename_dict)

    print(f"Clean data shape: {clean_data.shape}")
    print(f"Clean data columns: {list(clean_data.columns)}")

    # Clean SA2 codes
    clean_data = clean_data.dropna(subset=[sa2_code_col])
    clean_data[sa2_code_col] = clean_data[sa2_code_col].astype(str).str.replace('.0', '')

    # Remove non-numeric SA2 codes
    valid_mask = clean_data[sa2_code_col].str.match(r'^\d{9}$')
    clean_data = clean_data[valid_mask]

    print(f"After cleaning SA2 codes: {clean_data.shape}")

    # Convert population columns to numeric
    for year in year_mapping.keys():
        clean_data[year] = pd.to_numeric(clean_data[year], errors='coerce')

    # Remove rows with all missing population data
    pop_columns = list(year_mapping.keys())
    clean_data = clean_data.dropna(subset=pop_columns, how='all')

    print(f"Final clean data shape: {clean_data.shape}")

    # Show sample
    print("\nSample of clean data:")
    print(clean_data.head(10).to_string())

    # Show statistics
    print(f"\n2024 Population Statistics:")
    if 2024 in clean_data.columns:
        print(clean_data[2024].describe())

    return clean_data

def verify_with_shapefile(clean_data, sa2_code_col):
    """Verify SA2 codes match with shapefile"""

    print("\n=== VERIFYING WITH SHAPEFILE ===")

    try:
        import geopandas as gpd

        # Load SA2 shapefile
        sa2_gdf = gpd.read_file("sa2-shape/SA2_2021_AUST_GDA2020.shp")
        shapefile_codes = set(sa2_gdf['SA2_CODE21'].astype(str))

        population_codes = set(clean_data[sa2_code_col].astype(str))

        print(f"Shapefile SA2 codes: {len(shapefile_codes)}")
        print(f"Population data SA2 codes: {len(population_codes)}")

        # Check overlap
        matches = shapefile_codes.intersection(population_codes)
        shapefile_only = shapefile_codes - population_codes
        population_only = population_codes - shapefile_codes

        print(f"Matching codes: {len(matches)}")
        print(f"In shapefile only: {len(shapefile_only)}")
        print(f"In population data only: {len(population_only)}")

        if len(matches) > 0:
            match_rate = len(matches) / len(shapefile_codes) * 100
            print(f"Match rate: {match_rate:.1f}%")

        return len(matches) > len(shapefile_codes) * 0.8  # 80% match is good

    except Exception as e:
        print(f"Error verifying with shapefile: {e}")
        return False

if __name__ == "__main__":
    # Extract data
    df = extract_sa2_population_data()

    if df is not None:
        # Identify year columns
        year_mapping = identify_year_columns(df)

        if year_mapping:
            # Clean and structure data
            clean_data = clean_and_structure_data(df, year_mapping)

            if clean_data is not None:
                # Save cleaned data
                output_file = "sa2_population_2021_2024.csv"
                clean_data.to_csv(output_file, index=False)
                print(f"\nCleaned data saved to: {output_file}")

                # Verify with shapefile
                verification_passed = verify_with_shapefile(clean_data, 'SA2 code')

                if verification_passed:
                    print("\n✅ Data extraction and verification completed successfully!")
                else:
                    print("\n⚠️  Data extracted but verification found some mismatches")

        else:
            print("Could not identify year columns")
    else:
        print("Could not extract data from Excel file")