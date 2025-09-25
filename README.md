# Population Data Analysis Scripts

Python scripts for analyzing Australian population growth data at SA2 and SAL levels.

## Required Data Files

Before running the scripts, download these data files:

### Shape Files (too large for GitHub)
1. **SA2 2021 Boundaries**: Download from [ABS](https://www.abs.gov.au/statistics/standards/australian-statistical-geography-standard-asgs-edition-3/jul2021-jun2026/access-and-downloads/digital-boundary-files)
   - Extract to `sa2-shape/` directory
   - File: `SA2_2021_AUST_GDA2020.shp` (and associated files)

2. **SAL 2021 Boundaries**: Download from [ABS](https://www.abs.gov.au/statistics/standards/australian-statistical-geography-standard-asgs-edition-3/jul2021-jun2026/access-and-downloads/digital-boundary-files)
   - Extract to `sal-shape/` directory
   - File: `SAL_2021_AUST_GDA94.shp` (and associated files)

### Directory Structure
```
project/
├── sa2-shape/
│   ├── SA2_2021_AUST_GDA2020.shp
│   ├── SA2_2021_AUST_GDA2020.dbf
│   └── ... (other shape files)
├── sal-shape/
│   ├── SAL_2021_AUST_GDA94.shp
│   ├── SAL_2021_AUST_GDA94.dbf
│   └── ... (other shape files)
└── scripts...
```

## Installation

```bash
pip install -r requirements.txt
```

## Usage

1. **Transform Census Data**: `python transform_census_data.py`
2. **Extract SA2 Data**: `python extract_sa2.py`
3. **Calculate Growth**: `python calculate_sa2_growth.py`
4. **Apply SAL Growth**: `python apply_sal_growth.py`

## Output Files

Scripts generate CSV files with population and growth analysis data (excluded from git).