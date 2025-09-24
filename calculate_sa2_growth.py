import pandas as pd
import numpy as np

def load_population_data():
    """Load the cleaned SA2 population data"""

    print("=== LOADING SA2 POPULATION DATA ===")

    df = pd.read_csv("sa2_population_2021_2024.csv")
    print(f"Loaded data shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    print(f"\nSample data:")
    print(df.head().to_string())

    return df

def calculate_growth_rates(df):
    """Calculate year-over-year and overall growth rates"""

    print("\n=== CALCULATING GROWTH RATES ===")

    # Make a copy to work with
    growth_df = df.copy()

    # Calculate year-over-year growth rates (as percentages)
    growth_df['growth_2021_2022'] = ((growth_df['2022'] - growth_df['2021']) / growth_df['2021']) * 100
    growth_df['growth_2022_2023'] = ((growth_df['2023'] - growth_df['2022']) / growth_df['2022']) * 100
    growth_df['growth_2023_2024'] = ((growth_df['2024'] - growth_df['2023']) / growth_df['2023']) * 100

    # Calculate overall 2021→2024 growth rate
    growth_df['growth_2021_2024'] = ((growth_df['2024'] - growth_df['2021']) / growth_df['2021']) * 100

    # Calculate average annual growth rate
    growth_df['avg_annual_growth'] = growth_df['growth_2021_2024'] / 3

    print(f"Growth rates calculated for {len(growth_df)} SA2 areas")

    # Handle infinite values (division by zero when 2021 population = 0)
    infinite_mask = np.isinf(growth_df[['growth_2021_2022', 'growth_2022_2023',
                                       'growth_2023_2024', 'growth_2021_2024']]).any(axis=1)

    print(f"Found {infinite_mask.sum()} SA2s with infinite growth rates (zero baseline population)")

    # Replace infinite values with NaN for statistical analysis
    growth_cols = ['growth_2021_2022', 'growth_2022_2023', 'growth_2023_2024',
                   'growth_2021_2024', 'avg_annual_growth']

    for col in growth_cols:
        growth_df[col] = growth_df[col].replace([np.inf, -np.inf], np.nan)

    return growth_df

def identify_growth_trends(growth_df):
    """Identify growth trends for each SA2"""

    print("\n=== IDENTIFYING GROWTH TRENDS ===")

    # Calculate trend indicators
    growth_df['trend_category'] = 'unknown'

    # Get year-over-year growth rates
    y1 = growth_df['growth_2021_2022']
    y2 = growth_df['growth_2022_2023']
    y3 = growth_df['growth_2023_2024']

    # Define thresholds
    steady_threshold = 1.0  # Within 1% considered steady

    # Accelerating: each year shows higher growth
    accelerating = (y2 > y1) & (y3 > y2) & ~pd.isna(y1) & ~pd.isna(y2) & ~pd.isna(y3)

    # Decelerating: each year shows lower growth
    decelerating = (y2 < y1) & (y3 < y2) & ~pd.isna(y1) & ~pd.isna(y2) & ~pd.isna(y3)

    # Steady: relatively consistent growth (within threshold)
    y1_y2_diff = abs(y2 - y1)
    y2_y3_diff = abs(y3 - y2)
    steady = (y1_y2_diff <= steady_threshold) & (y2_y3_diff <= steady_threshold) & ~pd.isna(y1) & ~pd.isna(y2) & ~pd.isna(y3)

    # Volatile: large swings between years
    volatile = ((y1_y2_diff > 5) | (y2_y3_diff > 5)) & ~accelerating & ~decelerating & ~steady & ~pd.isna(y1) & ~pd.isna(y2) & ~pd.isna(y3)

    # High growth: average annual growth > 5%
    high_growth = growth_df['avg_annual_growth'] > 5

    # Declining: negative overall growth
    declining = growth_df['growth_2021_2024'] < 0

    # Apply categories
    growth_df.loc[accelerating, 'trend_category'] = 'accelerating'
    growth_df.loc[decelerating, 'trend_category'] = 'decelerating'
    growth_df.loc[steady, 'trend_category'] = 'steady'
    growth_df.loc[volatile, 'trend_category'] = 'volatile'
    growth_df.loc[high_growth, 'trend_category'] = 'high_growth'
    growth_df.loc[declining, 'trend_category'] = 'declining'

    # Count trends
    trend_counts = growth_df['trend_category'].value_counts()
    print("Growth trend distribution:")
    print(trend_counts)

    return growth_df

def flag_outliers_and_quality_issues(growth_df):
    """Flag outliers and potential data quality issues"""

    print("\n=== FLAGGING OUTLIERS AND DATA QUALITY ISSUES ===")

    # Initialize flags
    growth_df['data_quality_flags'] = ''

    # Flag 1: Zero population in any year
    zero_pop = (growth_df['2021'] == 0) | (growth_df['2022'] == 0) | (growth_df['2023'] == 0) | (growth_df['2024'] == 0)
    growth_df.loc[zero_pop, 'data_quality_flags'] += 'ZERO_POPULATION;'

    # Flag 2: Extreme growth rates (> 100% or < -50% in a single year)
    extreme_growth = (
        (abs(growth_df['growth_2021_2022']) > 100) |
        (abs(growth_df['growth_2022_2023']) > 100) |
        (abs(growth_df['growth_2023_2024']) > 100) |
        (growth_df['growth_2021_2022'] < -50) |
        (growth_df['growth_2022_2023'] < -50) |
        (growth_df['growth_2023_2024'] < -50)
    )
    growth_df.loc[extreme_growth, 'data_quality_flags'] += 'EXTREME_GROWTH;'

    # Flag 3: Statistical outliers using IQR method for overall growth
    overall_growth = growth_df['growth_2021_2024'].dropna()
    if len(overall_growth) > 0:
        Q1 = overall_growth.quantile(0.25)
        Q3 = overall_growth.quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR

        outliers = (growth_df['growth_2021_2024'] < lower_bound) | (growth_df['growth_2021_2024'] > upper_bound)
        growth_df.loc[outliers, 'data_quality_flags'] += 'STATISTICAL_OUTLIER;'

        print(f"Statistical outlier bounds: {lower_bound:.1f}% to {upper_bound:.1f}%")

    # Flag 4: Very small populations (< 100) - more prone to volatile growth rates
    small_pop = growth_df['2021'] < 100
    growth_df.loc[small_pop, 'data_quality_flags'] += 'SMALL_POPULATION;'

    # Flag 5: Missing data
    missing_data = growth_df[['growth_2021_2022', 'growth_2022_2023', 'growth_2023_2024']].isna().any(axis=1)
    growth_df.loc[missing_data, 'data_quality_flags'] += 'MISSING_DATA;'

    # Count flags
    flag_counts = {}
    for flag in ['ZERO_POPULATION', 'EXTREME_GROWTH', 'STATISTICAL_OUTLIER', 'SMALL_POPULATION', 'MISSING_DATA']:
        count = growth_df['data_quality_flags'].str.contains(flag).sum()
        flag_counts[flag] = count
        print(f"{flag}: {count} SA2s")

    return growth_df, flag_counts

def generate_growth_statistics(growth_df):
    """Generate comprehensive growth statistics"""

    print("\n=== GROWTH STATISTICS SUMMARY ===")

    # Overall statistics
    total_sa2s = len(growth_df)
    valid_growth_data = growth_df['growth_2021_2024'].notna().sum()

    print(f"Total SA2 areas: {total_sa2s}")
    print(f"SA2s with valid growth data: {valid_growth_data}")

    # Growth rate statistics
    growth_stats = growth_df['growth_2021_2024'].describe()
    print(f"\n2021-2024 Overall Growth Rate Statistics:")
    print(growth_stats)

    # Year-over-year statistics
    yoy_cols = ['growth_2021_2022', 'growth_2022_2023', 'growth_2023_2024']
    print(f"\nYear-over-Year Growth Rate Statistics:")
    for col in yoy_cols:
        stats = growth_df[col].describe()
        print(f"\n{col}:")
        print(f"  Mean: {stats['mean']:.2f}%")
        print(f"  Median: {stats['50%']:.2f}%")
        print(f"  Std: {stats['std']:.2f}%")

    # Growth categories
    print(f"\nGrowth categories:")
    positive_growth = (growth_df['growth_2021_2024'] > 0).sum()
    negative_growth = (growth_df['growth_2021_2024'] < 0).sum()
    high_growth = (growth_df['growth_2021_2024'] > 10).sum()
    very_high_growth = (growth_df['growth_2021_2024'] > 25).sum()

    print(f"  Positive growth: {positive_growth} ({positive_growth/valid_growth_data*100:.1f}%)")
    print(f"  Negative growth: {negative_growth} ({negative_growth/valid_growth_data*100:.1f}%)")
    print(f"  High growth (>10%): {high_growth} ({high_growth/valid_growth_data*100:.1f}%)")
    print(f"  Very high growth (>25%): {very_high_growth} ({very_high_growth/valid_growth_data*100:.1f}%)")

    return {
        'total_sa2s': total_sa2s,
        'valid_growth_data': valid_growth_data,
        'growth_stats': growth_stats,
        'positive_growth': positive_growth,
        'negative_growth': negative_growth,
        'high_growth': high_growth,
        'very_high_growth': very_high_growth
    }

def save_results(growth_df, summary_stats, flag_counts):
    """Save all results to files"""

    print("\n=== SAVING RESULTS ===")

    # Save complete growth analysis
    output_file = "sa2_growth_analysis_2021_2024.csv"
    growth_df.to_csv(output_file, index=False)
    print(f"Complete growth analysis saved to: {output_file}")

    # Save summary report
    report_file = "sa2_growth_summary_report.txt"
    with open(report_file, 'w') as f:
        f.write("SA2 Population Growth Analysis Report 2021-2024\n")
        f.write("=" * 50 + "\n\n")

        f.write(f"Total SA2 areas analyzed: {summary_stats['total_sa2s']}\n")
        f.write(f"SA2s with valid growth data: {summary_stats['valid_growth_data']}\n\n")

        f.write("Overall Growth Statistics (2021-2024):\n")
        f.write(f"  Mean growth: {summary_stats['growth_stats']['mean']:.2f}%\n")
        f.write(f"  Median growth: {summary_stats['growth_stats']['50%']:.2f}%\n")
        f.write(f"  Standard deviation: {summary_stats['growth_stats']['std']:.2f}%\n")
        f.write(f"  Min growth: {summary_stats['growth_stats']['min']:.2f}%\n")
        f.write(f"  Max growth: {summary_stats['growth_stats']['max']:.2f}%\n\n")

        f.write("Growth Categories:\n")
        f.write(f"  Positive growth: {summary_stats['positive_growth']} areas\n")
        f.write(f"  Negative growth: {summary_stats['negative_growth']} areas\n")
        f.write(f"  High growth (>10%): {summary_stats['high_growth']} areas\n")
        f.write(f"  Very high growth (>25%): {summary_stats['very_high_growth']} areas\n\n")

        f.write("Data Quality Flags:\n")
        for flag, count in flag_counts.items():
            f.write(f"  {flag}: {count} areas\n")

    print(f"Summary report saved to: {report_file}")

    # Save high-growth and declining areas separately
    high_growth_areas = growth_df[growth_df['growth_2021_2024'] > 10].copy()
    if len(high_growth_areas) > 0:
        high_growth_file = "sa2_high_growth_areas.csv"
        high_growth_areas = high_growth_areas.sort_values('growth_2021_2024', ascending=False)
        high_growth_areas.to_csv(high_growth_file, index=False)
        print(f"High growth areas (>10%) saved to: {high_growth_file}")

    declining_areas = growth_df[growth_df['growth_2021_2024'] < 0].copy()
    if len(declining_areas) > 0:
        declining_file = "sa2_declining_areas.csv"
        declining_areas = declining_areas.sort_values('growth_2021_2024', ascending=True)
        declining_areas.to_csv(declining_file, index=False)
        print(f"Declining areas saved to: {declining_file}")

def main():
    """Main function to execute growth analysis"""

    try:
        # Load data
        df = load_population_data()

        # Calculate growth rates
        growth_df = calculate_growth_rates(df)

        # Identify trends
        growth_df = identify_growth_trends(growth_df)

        # Flag outliers and quality issues
        growth_df, flag_counts = flag_outliers_and_quality_issues(growth_df)

        # Generate statistics
        summary_stats = generate_growth_statistics(growth_df)

        # Save results
        save_results(growth_df, summary_stats, flag_counts)

        print("\n" + "="*50)
        print("GROWTH ANALYSIS COMPLETED SUCCESSFULLY!")
        print("="*50)

        # Show top 10 fastest growing and declining areas
        print("\nTop 10 Fastest Growing SA2s (2021-2024):")
        top_growth = growth_df.nlargest(10, 'growth_2021_2024')[['SA2 code', 'SA2 name', 'growth_2021_2024', 'trend_category']]
        print(top_growth.to_string(index=False))

        print("\nTop 10 Most Declining SA2s (2021-2024):")
        top_decline = growth_df.nsmallest(10, 'growth_2021_2024')[['SA2 code', 'SA2 name', 'growth_2021_2024', 'trend_category']]
        print(top_decline.to_string(index=False))

    except Exception as e:
        print(f"Error in growth analysis: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()