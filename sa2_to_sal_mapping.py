import geopandas as gpd
import pandas as pd
from shapely.geometry import Point, Polygon
import numpy as np
from pathlib import Path

def load_shapefiles():
    """Load SA2 and SAL shapefiles"""
    print("Loading shapefiles...")

    # Load SA2 shapefile
    sa2_path = "sa2-shape/SA2_2021_AUST_GDA2020.shp"
    sa2_gdf = gpd.read_file(sa2_path)
    print(f"Loaded {len(sa2_gdf)} SA2 areas")

    # Load SAL shapefile
    sal_path = "sal-shape/SAL_2021_AUST_GDA94.shp"
    sal_gdf = gpd.read_file(sal_path)
    print(f"Loaded {len(sal_gdf)} SAL areas")

    return sa2_gdf, sal_gdf

def ensure_same_crs(sa2_gdf, sal_gdf):
    """Ensure both GeoDataFrames have the same coordinate reference system"""
    print("Checking coordinate reference systems...")

    print(f"SA2 CRS: {sa2_gdf.crs}")
    print(f"SAL CRS: {sal_gdf.crs}")

    # Convert both to a common CRS (GDA2020 / MGA zone 55 - suitable for Australia)
    target_crs = "EPSG:7855"

    if sa2_gdf.crs != target_crs:
        print(f"Converting SA2 to {target_crs}")
        sa2_gdf = sa2_gdf.to_crs(target_crs)

    if sal_gdf.crs != target_crs:
        print(f"Converting SAL to {target_crs}")
        sal_gdf = sal_gdf.to_crs(target_crs)

    return sa2_gdf, sal_gdf

def create_mapping_table(sa2_gdf, sal_gdf):
    """Create mapping table between SA2 and SAL areas based on spatial intersection"""
    print("Creating spatial mapping...")

    # Prepare lists to store mapping data
    mapping_data = []

    # Calculate areas for percentage calculations
    sa2_gdf['sa2_area'] = sa2_gdf.geometry.area
    sal_gdf['sal_area'] = sal_gdf.geometry.area

    # Spatial join to find intersections
    print("Performing spatial intersection...")
    intersections = gpd.overlay(sa2_gdf, sal_gdf, how='intersection')

    if len(intersections) == 0:
        print("No intersections found! Check coordinate systems.")
        return pd.DataFrame()

    # Calculate intersection areas
    intersections['intersection_area'] = intersections.geometry.area

    # Calculate percentages
    intersections['sa2_overlap_pct'] = (intersections['intersection_area'] / intersections['sa2_area']) * 100
    intersections['sal_overlap_pct'] = (intersections['intersection_area'] / intersections['sal_area']) * 100

    # Create mapping table
    mapping_columns = []

    # Identify key columns for SA2
    sa2_id_col = None
    sa2_name_col = None
    for col in sa2_gdf.columns:
        if 'SA2' in col.upper() and ('CODE' in col.upper() or 'ID' in col.upper()):
            sa2_id_col = col
        elif 'SA2' in col.upper() and 'NAME' in col.upper():
            sa2_name_col = col

    # Identify key columns for SAL
    sal_id_col = None
    sal_name_col = None
    for col in sal_gdf.columns:
        if 'SAL' in col.upper() and ('CODE' in col.upper() or 'ID' in col.upper()):
            sal_id_col = col
        elif 'SAL' in col.upper() and 'NAME' in col.upper():
            sal_name_col = col

    # Select relevant columns for mapping table
    mapping_cols = ['intersection_area', 'sa2_overlap_pct', 'sal_overlap_pct']

    if sa2_id_col:
        mapping_cols.insert(0, sa2_id_col)
    if sa2_name_col:
        mapping_cols.insert(-3, sa2_name_col)
    if sal_id_col:
        mapping_cols.insert(-3, sal_id_col)
    if sal_name_col:
        mapping_cols.insert(-3, sal_name_col)

    # Create final mapping table
    mapping_table = intersections[mapping_cols].copy()

    # Sort by SA2 overlap percentage (highest first)
    mapping_table = mapping_table.sort_values(['sa2_overlap_pct'], ascending=False)

    print(f"Created mapping table with {len(mapping_table)} relationships")

    return mapping_table

def create_sal_to_sa2_best_match(mapping_table):
    """Create 1-to-1 SAL to SA2 mapping by selecting the best match for each SAL"""
    print("\nCreating 1-to-1 SAL to SA2 mapping...")

    if len(mapping_table) == 0:
        print("No mapping data available")
        return pd.DataFrame()

    # Find SAL ID column
    sal_col = None
    for col in mapping_table.columns:
        if 'SAL' in col.upper() and ('CODE' in col.upper() or 'ID' in col.upper()):
            sal_col = col
            break

    if not sal_col:
        print("Could not find SAL ID column")
        return pd.DataFrame()

    # For each SAL, select the SA2 with the highest SAL overlap percentage
    # This ensures each SAL gets mapped to its best matching SA2
    best_matches = mapping_table.loc[mapping_table.groupby(sal_col)['sal_overlap_pct'].idxmax()]

    print(f"Created 1-to-1 mapping for {len(best_matches)} SAL areas")

    return best_matches

def analyze_mapping_quality(mapping_table, best_matches_table):
    """Analyze the quality of the mapping"""
    print("\n=== Mapping Analysis ===")

    if len(mapping_table) == 0:
        print("No mapping data available for analysis")
        return

    # Find SA2 and SAL ID columns
    sa2_col = None
    sal_col = None
    for col in mapping_table.columns:
        if 'SA2' in col.upper() and ('CODE' in col.upper() or 'ID' in col.upper()):
            sa2_col = col
        elif 'SAL' in col.upper() and ('CODE' in col.upper() or 'ID' in col.upper()):
            sal_col = col

    if sa2_col and sal_col:
        # Original mapping stats
        unique_sa2 = mapping_table[sa2_col].nunique()
        unique_sal = mapping_table[sal_col].nunique()
        print(f"Total intersections found: {len(mapping_table)}")
        print(f"Number of unique SA2 areas: {unique_sa2}")
        print(f"Number of unique SAL areas: {unique_sal}")

        # Best match stats
        print(f"\n1-to-1 Mapping Results:")
        print(f"SAL areas mapped: {len(best_matches_table)}")

        # Quality metrics for best matches
        avg_sal_overlap = best_matches_table['sal_overlap_pct'].mean()
        min_sal_overlap = best_matches_table['sal_overlap_pct'].min()
        print(f"Average SAL overlap in best matches: {avg_sal_overlap:.2f}%")
        print(f"Minimum SAL overlap in best matches: {min_sal_overlap:.2f}%")

        # Distribution of overlaps for best matches
        print(f"\nBest match SAL overlap distribution:")
        print(f"  >90%: {len(best_matches_table[best_matches_table['sal_overlap_pct'] > 90])}")
        print(f"  70-90%: {len(best_matches_table[(best_matches_table['sal_overlap_pct'] > 70) & (best_matches_table['sal_overlap_pct'] <= 90)])}")
        print(f"  50-70%: {len(best_matches_table[(best_matches_table['sal_overlap_pct'] > 50) & (best_matches_table['sal_overlap_pct'] <= 70)])}")
        print(f"  <50%: {len(best_matches_table[best_matches_table['sal_overlap_pct'] <= 50])}")

        # Check for any SAL areas that might be missing
        if sal_col in best_matches_table.columns:
            mapped_sals = set(best_matches_table[sal_col])
            all_sals = set(mapping_table[sal_col])
            missing_sals = all_sals - mapped_sals
            if missing_sals:
                print(f"\nWarning: {len(missing_sals)} SAL areas not mapped: {list(missing_sals)[:10]}{'...' if len(missing_sals) > 10 else ''}")
            else:
                print(f"\nAll {len(all_sals)} SAL areas successfully mapped!")

def main():
    """Main function to execute the mapping process"""
    try:
        # Load shapefiles
        sa2_gdf, sal_gdf = load_shapefiles()

        # Ensure same CRS
        sa2_gdf, sal_gdf = ensure_same_crs(sa2_gdf, sal_gdf)

        # Create mapping table
        mapping_table = create_mapping_table(sa2_gdf, sal_gdf)

        # Check for SALs in original file that had no spatial intersection
        sal_id_col = next((col for col in sal_gdf.columns if 'SAL' in col.upper() and ('CODE' in col.upper() or 'ID' in col.upper())), None)
        mapping_sal_ids = set(mapping_table[sal_id_col]) if sal_id_col else set()
        all_sal_ids = set(sal_gdf[sal_id_col]) if sal_id_col else set()
        unmapped_sals = all_sal_ids - mapping_sal_ids

        if unmapped_sals:
            print(f"\n{len(unmapped_sals)} SALs had no spatial intersection with any SA2.")
            print(f"Example SALs not matched: {list(unmapped_sals)[:5]}")
        else:
            print("All SALs intersected with at least one SA2.")

        if len(mapping_table) > 0:
            # Create 1-to-1 SAL to SA2 mapping (best match for each SAL)
            best_sal_matches = create_sal_to_sa2_best_match(mapping_table)

            if len(best_sal_matches) > 0:
                # Save 1-to-1 mapping
                sal_to_sa2_file = "sal_to_sa2_mapping.csv"
                best_sal_matches.to_csv(sal_to_sa2_file, index=False)
                print(f"\n1-to-1 SAL to SA2 mapping saved to: {sal_to_sa2_file}")

                # Analyze mapping quality
                analyze_mapping_quality(mapping_table, best_sal_matches)

                # Display sample of 1-to-1 results
                print(f"\n=== Sample Mapping Results ===")
                print(best_sal_matches.head(10).to_string())

        print("\nMapping process completed successfully!")

    except Exception as e:
        print(f"Error: {e}")
        print("Make sure you have geopandas installed: pip install geopandas")

if __name__ == "__main__":
    main()