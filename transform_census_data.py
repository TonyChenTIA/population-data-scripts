import pandas as pd
import numpy as np

def transform_census_data():
    # Read the original CSV
    df = pd.read_csv('sal_population_2021_2032_estimates.csv')

    # Create list to store transformed rows
    transformed_rows = []

    # Years to extract (2021-2032)
    years = [2021, 2022, 2023, 2024, 2025, 2026, 2027, 2028, 2029, 2030, 2031, 2032]

    # Process each row in the original data
    for _, row in df.iterrows():
        sal_code = row['sal_code']
        sal_name = row['sal_name']

        # Extract population for each year
        for year in years:
            if year == 2021:
                population = row['population_2021']
            else:
                population = row[f'population_{year}_estimated']

            # Only add if population is not null
            if pd.notna(population):
                transformed_rows.append({
                    'sal_code': sal_code,
                    'sal_name': sal_name,
                    'year': year,
                    'population': int(round(population))
                })

    # Create new DataFrame
    transformed_df = pd.DataFrame(transformed_rows)

    # Sort by sal_code and year
    transformed_df = transformed_df.sort_values(['sal_code', 'year'])

    # Save to new CSV
    transformed_df.to_csv('census_population_transformed.csv', index=False)

    print(f"Transformation complete!")
    print(f"Original rows: {len(df)}")
    print(f"Transformed rows: {len(transformed_df)}")
    print(f"Years covered: {sorted(transformed_df['year'].unique())}")

    # Show first few rows
    print("\nFirst 10 rows of transformed data:")
    print(transformed_df.head(10))

if __name__ == "__main__":
    transform_census_data()