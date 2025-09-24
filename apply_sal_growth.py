import pandas as pd
import numpy as np

def apply_sa2_growth_to_sal():
    """
    Apply SA2 growth rates to SAL level population data using 1:1 mapping.
    Calculate population estimates from 2021 up to 2032.
    """

    # Load data
    print("Loading data files...")
    sa2_growth = pd.read_csv('sa2_growth_analysis_2021_2024.csv')
    sal_to_sa2 = pd.read_csv('sal_to_sa2_mapping.csv')
    sal_pop_2021 = pd.read_csv('sal_population_2021.csv')

    # Clean column names
    sa2_growth.columns = sa2_growth.columns.str.strip()
    sal_to_sa2.columns = sal_to_sa2.columns.str.strip()
    sal_pop_2021.columns = sal_pop_2021.columns.str.strip()

    print(f"Loaded {len(sa2_growth)} SA2 growth records")
    print(f"Loaded {len(sal_to_sa2)} SAL-SA2 mappings (1:1)")
    print(f"Loaded {len(sal_pop_2021)} SAL population records")

    # Handle duplicate SAL entries in population data by taking the mean
    sal_pop_2021 = sal_pop_2021.groupby('sal_code', as_index=False).agg({
        'sal_name': 'first',
        'population': 'mean'
    })
    print(f"After deduplication: {len(sal_pop_2021)} unique SALs")

    # Rename population column for clarity
    sal_pop_2021.rename(columns={'population': 'population_2021'}, inplace=True)

    # Find SA2 and SAL code columns
    sa2_code_col_growth = next((col for col in sa2_growth.columns if 'SA2' in col.upper() and 'CODE' in col.upper()), None)
    sa2_code_col_mapping = next((col for col in sal_to_sa2.columns if 'SA2' in col.upper() and 'CODE' in col.upper()), None)
    sal_code_col_mapping = next((col for col in sal_to_sa2.columns if 'SAL' in col.upper() and 'CODE' in col.upper()), None)

    print(f"Using SA2 code column from growth data: {sa2_code_col_growth}")
    print(f"Using SA2 code column from mapping: {sa2_code_col_mapping}")
    print(f"Using SAL code column from mapping: {sal_code_col_mapping}")

    # Merge SAL-SA2 mapping with SA2 growth data
    growth_mapping = sal_to_sa2.merge(
        sa2_growth[[sa2_code_col_growth, 'growth_2021_2024', 'avg_annual_growth']],
        left_on=sa2_code_col_mapping,
        right_on=sa2_code_col_growth,
        how='left'
    )
    print(f"Merged growth data: {len(growth_mapping)} records")

    # Merge SAL population with growth mapping
    sal_results = sal_pop_2021.merge(
        growth_mapping,
        left_on='sal_code',
        right_on=sal_code_col_mapping,
        how='left'
    )

    # Fill missing growth rates with 0
    sal_results['growth_2021_2024'] = sal_results['growth_2021_2024'].fillna(0.0)
    sal_results['avg_annual_growth'] = sal_results['avg_annual_growth'].fillna(0.0)

    # Compute annualized growth for 2021–2024
    sal_results['annual_growth_2021_2024'] = (1 + sal_results['growth_2021_2024'] / 100) ** (1/3) - 1

    # Calculate year-by-year population from 2021 to 2024
    sal_results['population_2022_estimated'] = sal_results['population_2021'] * (1 + sal_results['annual_growth_2021_2024'])
    sal_results['population_2023_estimated'] = sal_results['population_2022_estimated'] * (1 + sal_results['annual_growth_2021_2024'])
    sal_results['population_2024_estimated'] = sal_results['population_2023_estimated'] * (1 + sal_results['annual_growth_2021_2024'])

    # Calculate 2025 based on avg annual growth
    sal_results['population_2025_estimated'] = sal_results['population_2024_estimated'] * (1 + sal_results['avg_annual_growth'] / 100)

    # Extend projections to 2032
    last_year = 2025
    for year in range(2026, 2033):
        col_name = f'population_{year}_estimated'
        sal_results[col_name] = sal_results[f'population_{last_year}_estimated'] * (1 + sal_results['avg_annual_growth'] / 100)
        last_year = year

    # Count missing mappings
    missing_mappings = sal_results['growth_2021_2024'].isna().sum()
    if missing_mappings > 0:
        print(f"Warning: {missing_mappings} SAL areas have no SA2 growth data")

    # Final columns for output
    final_cols = ['sal_code', 'sal_name', 'population_2021', 'growth_2021_2024', 'avg_annual_growth',
                  'population_2022_estimated', 'population_2023_estimated', 'population_2024_estimated',
                  'population_2025_estimated']
    for year in range(2026, 2033):
        final_cols.append(f'population_{year}_estimated')

    final_results = sal_results[final_cols].copy()

    # Rename growth columns for clarity
    rename_cols = ['sal_code', 'sal_name', 'population_2021', 'growth_rate_2021_2024_pct', 'annual_growth_rate_pct',
                   'population_2022_estimated', 'population_2023_estimated', 'population_2024_estimated',
                   'population_2025_estimated']
    rename_cols += [f'population_{year}_estimated' for year in range(2026, 2033)]
    final_results.columns = rename_cols

    return final_results


def generate_summary_stats(results_df):
    """Generate summary statistics for the growth application."""

    print("\n" + "="*60)
    print("SUMMARY STATISTICS")
    print("="*60)

    print(f"Total SALs processed: {len(results_df):,}")
    sals_with_growth = len(results_df[results_df['growth_rate_2021_2024_pct'] != 0])
    print(f"SALs with growth data: {sals_with_growth:,}")

    print(f"\nPopulation totals:")
    print(f"  2021 actual: {results_df['population_2021'].sum():,.0f}")
    print(f"  2022 estimated: {results_df['population_2022_estimated'].sum():,.0f}")
    print(f"  2023 estimated: {results_df['population_2023_estimated'].sum():,.0f}")
    print(f"  2024 estimated: {results_df['population_2024_estimated'].sum():,.0f}")
    print(f"  2025 estimated: {results_df['population_2025_estimated'].sum():,.0f}")
    for year in range(2026, 2033):
        print(f"  {year} estimated: {results_df[f'population_{year}_estimated'].sum():,.0f}")


if __name__ == "__main__":
    results = apply_sa2_growth_to_sal()
    generate_summary_stats(results)

    output_file = 'sal_population_2021_2032_estimates.csv'
    try:
        results.to_csv(output_file, index=False)
        print(f"\nResults saved to: {output_file}")
    except PermissionError:
        print(f"\nCould not save to {output_file} (file may be open). Results are available in memory.")

    print(f"\nFirst 10 results:")
    print(results.head(10).to_string(index=False))
