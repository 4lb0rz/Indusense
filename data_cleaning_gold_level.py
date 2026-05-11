"""
================================================================================
                    GOLD LEVEL DATA CLEANING PIPELINE
================================================================================

PURPOSE:
    This module implements a comprehensive data cleaning pipeline for sensor
    data (temperature and pressure) to create a "gold level" dataset.
    
    A "gold level" dataset is:
    - Free of duplicates
    - Free of invalid/null values (properly handled)
    - With anomalies identified and flagged
    - Properly typed and validated
    - Ready for analysis and modeling

PROCESS OVERVIEW:
    1. Load raw sensor data
    2. Exploratory Data Analysis (basic stats)
    3. Duplicate detection and removal
    4. Data type validation
    5. Range validation (outlier detection)
    6. Statistical anomaly detection (IQR method)
    7. Generate comprehensive anomaly report
    8. Create and export golden dataset

AUTHOR: Data Pipeline Team
DATE: 2026-05-11
================================================================================
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Tuple, Dict, List
import json
from datetime import datetime

# ============================================================================
# SECTION 1: CONFIGURATION AND PATHS
# ============================================================================
"""
EXPLANATION:
This section sets up all paths and configuration constants.
It follows the DRY (Don't Repeat Yourself) principle by defining paths once.

- BASE_DIR: Project root directory
- DATA_DIR: Where raw data files are stored
- OUTPUT_DIR: Where cleaned data will be exported
- DATA_FILES: Dictionary mapping dataset names to file paths and delimiters
"""

BASE_DIR = Path(__file__).parent
DATA_DIR = Path("/Users/alborz/DevSpace/AI Cours Formation IA/Data")
OUTPUT_DIR = BASE_DIR / "golden_data"

# Create output directory if it doesn't exist
OUTPUT_DIR.mkdir(exist_ok=True)

# File paths and their delimiters
DATA_FILES = {
    "pressure": {
        "path": DATA_DIR / "capteurs_pression.tsv",
        "sep": "\t",
        "type": "pressure"
    },
    "temperature": {
        "path": DATA_DIR / "capteurs_temperature.csv",
        "sep": ";",
        "type": "temperature"
    }
}

# Expected value ranges for sensor data (domain knowledge)
# These are reasonable ranges for industrial sensors
VALID_RANGES = {
    "pressure": {
        "min": 0,      # Pressure cannot be negative
        "max": 500,    # Typical max industrial pressure (bars)
        "unit": "bar"
    },
    "temperature": {
        "min": -50,    # Typical min for industrial equipment
        "max": 150,    # Typical max for industrial equipment
        "unit": "°C"
    }
}


# ============================================================================
# SECTION 2: DATA LOADING
# ============================================================================
"""
EXPLANATION:
This section loads the raw data from CSV/TSV files.

The load_dataset() function:
- Takes a file path and delimiter as parameters
- Uses pandas.read_csv() to load the file
- Returns the dataframe
- Handles file not found errors gracefully

Why separate function:
- Reusable for multiple files (DRY principle)
- Easier to test
- Easy to add error handling later
"""

def load_dataset(file_path: Path, sep: str = ",") -> pd.DataFrame:
    """
    Load a dataset from a CSV or TSV file.
    
    Parameters:
    -----------
    file_path : Path
        Path object pointing to the data file
    sep : str
        Delimiter used in the file (default: comma)
    
    Returns:
    --------
    pd.DataFrame
        Loaded dataset
    
    Raises:
    -------
    FileNotFoundError
        If the file does not exist
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    try:
        df = pd.read_csv(file_path, sep=sep)
        print(f"✓ Successfully loaded: {file_path.name}")
        print(f"  Shape: {df.shape[0]} rows × {df.shape[1]} columns\n")
        return df
    except Exception as e:
        print(f"✗ Error loading {file_path.name}: {e}")
        raise


# ============================================================================
# SECTION 3: EXPLORATORY DATA ANALYSIS (EDA)
# ============================================================================
"""
EXPLANATION:
This section provides basic statistics about the data BEFORE cleaning.

Why this matters:
- Understand the data structure
- Identify column types and names
- Spot obvious issues early
- Establish baseline for comparison after cleaning

The function returns:
- Number of rows and columns
- Data types of each column
- Missing value counts
- Basic statistics (mean, min, max, etc.)
"""

def explore_dataset(df: pd.DataFrame, name: str) -> None:
    """
    Print basic exploration information about a dataset.
    
    Parameters:
    -----------
    df : pd.DataFrame
        The dataset to explore
    name : str
        Name/description of the dataset (for printing)
    """
    print(f"\n{'='*70}")
    print(f"DATASET EXPLORATION: {name}")
    print(f"{'='*70}")
    
    print(f"\nShape: {df.shape[0]} rows × {df.shape[1]} columns")
    
    print(f"\nColumn Information:")
    print(f"{'-'*70}")
    for col in df.columns:
        dtype = df[col].dtype
        null_count = df[col].isna().sum()
        null_pct = (null_count / len(df)) * 100
        print(f"  {col:20} | Type: {str(dtype):10} | Nulls: {null_count:5} ({null_pct:.1f}%)")
    
    print(f"\nBasic Statistics:")
    print(f"{'-'*70}")
    print(df.describe())
    
    print(f"\nFirst 5 rows:")
    print(f"{'-'*70}")
    print(df.head())


# ============================================================================
# SECTION 4: DUPLICATE DETECTION AND REMOVAL
# ============================================================================
"""
EXPLANATION:
Duplicates are exact copies of rows that don't add information and should be removed.

What constitutes a duplicate:
- Exact same values in all columns (row-level duplicates)
- Same machine_id + timestamp + sensor_type + value

Why remove duplicates:
- Skews analysis (gives more weight to copied records)
- Wastes storage space
- Can indicate data pipeline errors
- Violates "single source of truth" principle

Methods used:
1. Full row duplicates: df.duplicated()
2. Business logic duplicates: Same machine/time/sensor/value
"""

def detect_duplicates(df: pd.DataFrame, sensor_type: str) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Detect and separate duplicate rows from unique rows.
    
    Parameters:
    -----------
    df : pd.DataFrame
        The dataset to check for duplicates
    sensor_type : str
        Type of sensor ('pressure' or 'temperature')
    
    Returns:
    --------
    Tuple[pd.DataFrame, pd.DataFrame]
        (unique_rows, duplicate_rows)
    """
    print(f"\n{'='*70}")
    print(f"DUPLICATE DETECTION: {sensor_type.upper()}")
    print(f"{'='*70}")
    
    # Method 1: Full row duplicates
    duplicates_full = df[df.duplicated(keep=False)].sort_values(by=list(df.columns))
    duplicate_count_full = len(df[df.duplicated(keep='first')])
    
    print(f"\nFull row duplicates: {duplicate_count_full}")
    if duplicate_count_full > 0:
        print(f"Sample duplicates:")
        print(duplicates_full.head(10))
    
    # Method 2: Duplicates based on key columns (if they exist)
    key_columns = [col for col in df.columns if col in ['machine_id', 'sensor_id', 'timestamp', 'value']]
    if len(key_columns) > 1:
        duplicates_key = df[df.duplicated(subset=key_columns, keep=False)]
        print(f"\nDuplicates by key columns {key_columns}: {len(df[df.duplicated(subset=key_columns, keep='first')])}")
    
    # Remove duplicates: keep first occurrence
    df_unique = df.drop_duplicates(keep='first')
    df_dupes = df[df.duplicated(keep=False)].sort_values(by=list(df.columns))
    
    print(f"\n✓ Duplicates removed: {len(df) - len(df_unique)}")
    print(f"✓ Unique rows remaining: {len(df_unique)}")
    
    return df_unique, df_dupes


# ============================================================================
# SECTION 5: DATA TYPE VALIDATION
# ============================================================================
"""
EXPLANATION:
Validates that columns are in the correct data type.

Why this matters:
- Timestamps must be datetime (not strings)
- Numeric values must be float/int (not strings)
- Prevents calculation errors later

This section:
1. Identifies columns that should be numeric
2. Attempts to convert them
3. Flags conversion failures
4. Identifies columns that should be datetime
5. Converts them properly
"""

def validate_data_types(df: pd.DataFrame, sensor_type: str) -> pd.DataFrame:
    """
    Validate and convert data types to appropriate formats.
    
    Parameters:
    -----------
    df : pd.DataFrame
        The dataset to validate
    sensor_type : str
        Type of sensor ('pressure' or 'temperature')
    
    Returns:
    --------
    pd.DataFrame
        Dataset with corrected data types
    """
    print(f"\n{'='*70}")
    print(f"DATA TYPE VALIDATION: {sensor_type.upper()}")
    print(f"{'='*70}")
    
    df = df.copy()
    
    print(f"\nBefore conversion:")
    print(df.dtypes)
    
    # Identify numeric columns (any column with 'value', 'temp', 'pressure', etc.)
    numeric_cols = [col for col in df.columns if any(
        keyword in col.lower() for keyword in ['value', 'temp', 'pressure', 'count', 'bar']
    ) and col not in ['sensor_id', 'machine_id']]
    
    # Convert numeric columns
    for col in numeric_cols:
        try:
            df[col] = pd.to_numeric(df[col], errors='coerce')
            print(f"✓ Converted {col} to numeric")
        except Exception as e:
            print(f"⚠ Could not convert {col}: {e}")
    
    # Identify timestamp columns
    datetime_cols = [col for col in df.columns if any(
        keyword in col.lower() for keyword in ['time', 'date', 'stamp']
    )]
    
    # Convert datetime columns - try different formats
    for col in datetime_cols:
        try:
            # Try with infer_datetime_format and mixed format
            df[col] = pd.to_datetime(df[col], format='mixed', utc=False, errors='coerce')
            print(f"✓ Converted {col} to datetime")
        except Exception as e:
            print(f"⚠ Could not convert {col}: {e}")
    
    print(f"\nAfter conversion:")
    print(df.dtypes)
    
    return df


# ============================================================================
# SECTION 6: RANGE VALIDATION (BASIC OUTLIER DETECTION)
# ============================================================================
"""
EXPLANATION:
Checks if values fall within physically possible ranges.

For example:
- Temperature cannot be -300°C
- Pressure cannot be negative
- Values exceeding domain knowledge ranges are flagged

This is a simple but effective first filter.
Rows with out-of-range values are flagged but NOT deleted.
This allows the analyst to decide what to do with them.
"""

def check_value_ranges(df: pd.DataFrame, sensor_type: str) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Identify rows with values outside valid physical ranges.
    
    Parameters:
    -----------
    df : pd.DataFrame
        The dataset to check
    sensor_type : str
        Type of sensor ('pressure' or 'temperature')
    
    Returns:
    --------
    Tuple[pd.DataFrame, pd.DataFrame]
        (valid_rows, out_of_range_rows)
    """
    print(f"\n{'='*70}")
    print(f"RANGE VALIDATION: {sensor_type.upper()}")
    print(f"{'='*70}")
    
    valid_range = VALID_RANGES[sensor_type]
    min_val = valid_range['min']
    max_val = valid_range['max']
    unit = valid_range['unit']
    
    # Find the value column (try multiple patterns)
    value_col = [col for col in df.columns if any(
        keyword in col.lower() for keyword in ['value', 'bar', 'temp', 'pressure', 'temperature']
    ) and col.lower() not in ['machine_id', 'sensor_id', 'timestamp']]
    
    if not value_col:
        print(f"⚠ Could not find value column for {sensor_type}")
        return df, pd.DataFrame()
    
    value_col = value_col[0]
    
    print(f"\nValid range: {min_val}{unit} to {max_val}{unit}")
    
    # Create boolean masks
    out_of_range = (df[value_col] < min_val) | (df[value_col] > max_val)
    below_min = df[value_col] < min_val
    above_max = df[value_col] > max_val
    
    # Count issues
    out_of_range_count = out_of_range.sum()
    below_count = below_min.sum()
    above_count = above_max.sum()
    
    print(f"\nOut of range values: {out_of_range_count}")
    print(f"  - Below minimum ({min_val}): {below_count}")
    print(f"  - Above maximum ({max_val}): {above_count}")
    
    if out_of_range_count > 0:
        print(f"\nExamples of out-of-range values:")
        print(df[out_of_range][[col for col in df.columns if col != value_col] + [value_col]].head(10))
    
    # Separate valid and invalid rows
    df_valid = df[~out_of_range].copy()
    df_invalid = df[out_of_range].copy()
    
    print(f"\n✓ Valid rows: {len(df_valid)}")
    print(f"⚠ Invalid rows (flagged): {len(df_invalid)}")
    
    return df_valid, df_invalid


# ============================================================================
# SECTION 7: STATISTICAL ANOMALY DETECTION (IQR METHOD)
# ============================================================================
"""
EXPLANATION:
The Interquartile Range (IQR) method is a statistical approach to detect outliers.

How it works:
1. Calculate Q1 (25th percentile) and Q3 (75th percentile)
2. Calculate IQR = Q3 - Q1
3. Define bounds:
   - Lower bound = Q1 - 1.5 * IQR
   - Upper bound = Q3 + 1.5 * IQR
4. Values outside these bounds are flagged as anomalies

Why this matters:
- Detects unusual values even if they're within physical ranges
- Based on statistical distribution, not arbitrary rules
- Identifies measurement errors or unusual conditions
- More sophisticated than simple range checking

The factor 1.5 is standard in statistics and catches ~0.7% of data in normal distribution.
This can be adjusted: 
  - 1.5: Standard (catches outliers)
  - 3.0: More lenient (catches extreme outliers only)
"""

def detect_statistical_anomalies(df: pd.DataFrame, sensor_type: str) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Detect statistical anomalies using the Interquartile Range (IQR) method.
    
    Parameters:
    -----------
    df : pd.DataFrame
        The dataset to check (should be clean of null values)
    sensor_type : str
        Type of sensor ('pressure' or 'temperature')
    
    Returns:
    --------
    Tuple[pd.DataFrame, pd.DataFrame]
        (normal_rows, anomaly_rows)
    """
    print(f"\n{'='*70}")
    print(f"STATISTICAL ANOMALY DETECTION (IQR METHOD): {sensor_type.upper()}")
    print(f"{'='*70}")
    
    # Find the value column (try multiple patterns)
    value_col = [col for col in df.columns if any(
        keyword in col.lower() for keyword in ['value', 'bar', 'temp', 'pressure', 'temperature']
    ) and col.lower() not in ['machine_id', 'sensor_id', 'timestamp']]
    
    if not value_col:
        print(f"⚠ Could not find value column for {sensor_type}")
        return df, pd.DataFrame()
    
    value_col = value_col[0]
    
    # Calculate quartiles and IQR
    Q1 = df[value_col].quantile(0.25)
    Q3 = df[value_col].quantile(0.75)
    IQR = Q3 - Q1
    
    # Calculate bounds
    lower_bound = Q1 - 1.5 * IQR
    upper_bound = Q3 + 1.5 * IQR
    
    print(f"\nStatistical Summary:")
    print(f"  Q1 (25%): {Q1:.2f}")
    print(f"  Q3 (75%): {Q3:.2f}")
    print(f"  IQR: {IQR:.2f}")
    print(f"  Lower bound (Q1 - 1.5*IQR): {lower_bound:.2f}")
    print(f"  Upper bound (Q3 + 1.5*IQR): {upper_bound:.2f}")
    
    # Detect anomalies
    is_anomaly = (df[value_col] < lower_bound) | (df[value_col] > upper_bound)
    
    below_bound = df[value_col] < lower_bound
    above_bound = df[value_col] > upper_bound
    
    anomaly_count = is_anomaly.sum()
    below_count = below_bound.sum()
    above_count = above_bound.sum()
    
    print(f"\nAnomalies detected: {anomaly_count} ({(anomaly_count/len(df)*100):.2f}%)")
    print(f"  - Below lower bound: {below_count}")
    print(f"  - Above upper bound: {above_count}")
    
    if anomaly_count > 0:
        print(f"\nExamples of anomalies:")
        anomaly_df = df[is_anomaly].copy()
        anomaly_df['anomaly_type'] = 'high' if above_bound.any() else 'low'
        print(anomaly_df.head(10))
    
    # Separate normal and anomaly rows
    df_normal = df[~is_anomaly].copy()
    df_anomalies = df[is_anomaly].copy()
    df_anomalies['anomaly_bounds'] = f"[{lower_bound:.2f}, {upper_bound:.2f}]"
    
    print(f"\n✓ Normal rows: {len(df_normal)}")
    print(f"⚠ Anomaly rows (flagged): {len(df_anomalies)}")
    
    return df_normal, df_anomalies


# ============================================================================
# SECTION 8: MISSING VALUE ANALYSIS
# ============================================================================
"""
EXPLANATION:
Analyzes and handles missing values (NULL/NaN).

Types of missing values:
1. Missing completely at random (MCAR)
2. Missing at random (MAR)
3. Missing not at random (MNAR)

For sensor data:
- Small number of nulls: Usually remove the row
- Moderate nulls: Forward fill or interpolate (depending on context)
- High nulls (>30%): Flag the sensor as unreliable

This function reports on nulls but doesn't remove them by default.
The analyst can decide on the strategy.
"""

def analyze_missing_values(df: pd.DataFrame, sensor_type: str) -> Tuple[pd.DataFrame, Dict]:
    """
    Analyze missing values in the dataset.
    
    Parameters:
    -----------
    df : pd.DataFrame
        The dataset to check
    sensor_type : str
        Type of sensor ('pressure' or 'temperature')
    
    Returns:
    --------
    Tuple[pd.DataFrame, Dict]
        (df_no_nulls, null_analysis)
    """
    print(f"\n{'='*70}")
    print(f"MISSING VALUE ANALYSIS: {sensor_type.upper()}")
    print(f"{'='*70}")
    
    null_analysis = {
        'total_rows': len(df),
        'completely_null_rows': len(df[df.isna().all(axis=1)]),
        'partially_null_rows': len(df[df.isna().any(axis=1)]),
        'null_per_column': {}
    }
    
    print(f"\nMissing values per column:")
    for col in df.columns:
        null_count = df[col].isna().sum()
        null_pct = (null_count / len(df)) * 100
        null_analysis['null_per_column'][col] = {
            'count': int(null_count),
            'percentage': float(null_pct)
        }
        if null_count > 0:
            print(f"  {col:20} : {null_count:5} ({null_pct:.2f}%)")
    
    # Remove rows where critical columns are null
    df_no_nulls = df.dropna()
    removed_count = len(df) - len(df_no_nulls)
    
    print(f"\nRows with null values removed: {removed_count}")
    print(f"Rows remaining after null removal: {len(df_no_nulls)}")
    
    return df_no_nulls, null_analysis


# ============================================================================
# SECTION 9: COMPREHENSIVE ANOMALY REPORTING
# ============================================================================
"""
EXPLANATION:
Creates a detailed report of all anomalies found during the cleaning process.

The report includes:
- Summary statistics
- Duplicate information
- Out-of-range values
- Statistical anomalies
- Missing values
- Data quality metrics

This report is saved as JSON and can be used for:
- Audit trails
- Decision-making about data
- Machine learning model documentation
- Compliance and governance
"""

def generate_anomaly_report(
    sensor_type: str,
    original_count: int,
    duplicates: pd.DataFrame,
    out_of_range: pd.DataFrame,
    statistical_anomalies: pd.DataFrame,
    null_analysis: Dict,
    golden_count: int
) -> Dict:
    """
    Generate a comprehensive anomaly report.
    
    Parameters:
    -----------
    sensor_type : str
        Type of sensor
    original_count : int
        Original number of rows
    duplicates : pd.DataFrame
        Duplicate rows found
    out_of_range : pd.DataFrame
        Out-of-range value rows
    statistical_anomalies : pd.DataFrame
        Statistical anomaly rows
    null_analysis : Dict
        Missing value analysis
    golden_count : int
        Final count of golden data rows
    
    Returns:
    --------
    Dict
        Comprehensive report
    """
    report = {
        "sensor_type": sensor_type,
        "generation_time": datetime.now().isoformat(),
        "data_quality_metrics": {
            "original_rows": original_count,
            "golden_rows": golden_count,
            "data_retained_percentage": (golden_count / original_count * 100) if original_count > 0 else 0,
            "issues_found_count": len(duplicates) + len(out_of_range) + len(statistical_anomalies)
        },
        "duplicates": {
            "count": len(duplicates),
            "percentage": (len(duplicates) / original_count * 100) if original_count > 0 else 0,
            "description": "Exact row duplicates that were removed"
        },
        "out_of_range_values": {
            "count": len(out_of_range),
            "percentage": (len(out_of_range) / original_count * 100) if original_count > 0 else 0,
            "description": f"Values outside valid range {VALID_RANGES[sensor_type]}"
        },
        "statistical_anomalies": {
            "count": len(statistical_anomalies),
            "percentage": (len(statistical_anomalies) / original_count * 100) if original_count > 0 else 0,
            "description": "Values detected as outliers using IQR method"
        },
        "missing_values": null_analysis,
        "recommendations": []
    }
    
    # Add recommendations
    if report["data_quality_metrics"]["data_retained_percentage"] < 50:
        report["recommendations"].append(
            "WARNING: Less than 50% of data is retained. Review cleaning criteria."
        )
    
    if report["duplicates"]["percentage"] > 5:
        report["recommendations"].append(
            f"High duplicate rate ({report['duplicates']['percentage']:.1f}%). Check data source for pipeline issues."
        )
    
    if report["statistical_anomalies"]["percentage"] > 10:
        report["recommendations"].append(
            f"High anomaly rate ({report['statistical_anomalies']['percentage']:.1f}%). Consider adjusting IQR sensitivity."
        )
    
    if not report["recommendations"]:
        report["recommendations"].append("Data quality is good. Proceed with golden dataset.")
    
    return report


# ============================================================================
# SECTION 10: MAIN CLEANING PIPELINE
# ============================================================================
"""
EXPLANATION:
This is the main orchestration function that runs all cleaning steps in sequence.

The pipeline:
1. Loads data
2. Explores data (EDA)
3. Removes duplicates
4. Validates data types
5. Checks value ranges
6. Detects statistical anomalies
7. Handles missing values
8. Generates reports
9. Exports golden dataset

The function returns both the cleaned data and comprehensive anomaly reports.
"""

def run_cleaning_pipeline(sensor_type: str) -> Tuple[pd.DataFrame, Dict, Dict, Dict]:
    """
    Run the complete data cleaning pipeline for a sensor type.
    
    Parameters:
    -----------
    sensor_type : str
        Type of sensor ('pressure' or 'temperature')
    
    Returns:
    --------
    Tuple[pd.DataFrame, Dict, Dict, Dict]
        (golden_df, anomaly_report, all_anomalies, cleaning_stats)
    """
    print(f"\n\n{'='*70}")
    print(f"{'='*70}")
    print(f"STARTING PIPELINE FOR: {sensor_type.upper()}")
    print(f"{'='*70}")
    print(f"{'='*70}\n")
    
    # STEP 1: LOAD DATA
    file_info = DATA_FILES[sensor_type]
    df_raw = load_dataset(file_info['path'], file_info['sep'])
    original_count = len(df_raw)
    
    # STEP 2: EXPLORE DATA
    explore_dataset(df_raw, f"{sensor_type.upper()} Raw Data")
    
    # STEP 3: DETECT AND REMOVE DUPLICATES
    df_unique, df_duplicates = detect_duplicates(df_raw, sensor_type)
    
    # STEP 4: VALIDATE DATA TYPES
    df_typed = validate_data_types(df_unique, sensor_type)
    
    # STEP 5: CHECK VALUE RANGES
    df_valid_range, df_out_of_range = check_value_ranges(df_typed, sensor_type)
    
    # STEP 6: DETECT STATISTICAL ANOMALIES
    df_normal_stats, df_stat_anomalies = detect_statistical_anomalies(df_valid_range, sensor_type)
    
    # STEP 7: HANDLE MISSING VALUES
    df_golden, null_analysis = analyze_missing_values(df_normal_stats, sensor_type)
    
    # STEP 8: GENERATE ANOMALY REPORT
    anomaly_report = generate_anomaly_report(
        sensor_type,
        original_count,
        df_duplicates,
        df_out_of_range,
        df_stat_anomalies,
        null_analysis,
        len(df_golden)
    )
    
    # STEP 9: COMPILE ANOMALIES FOR USER REVIEW
    all_anomalies = {
        "duplicates": df_duplicates,
        "out_of_range": df_out_of_range,
        "statistical_anomalies": df_stat_anomalies
    }
    
    # STEP 10: COMPILE CLEANING STATISTICS
    cleaning_stats = {
        "original_rows": original_count,
        "duplicates_removed": len(df_duplicates),
        "out_of_range_rows": len(df_out_of_range),
        "statistical_anomalies": len(df_stat_anomalies),
        "null_rows_removed": null_analysis['partially_null_rows'],
        "golden_rows": len(df_golden),
        "retention_rate": (len(df_golden) / original_count * 100) if original_count > 0 else 0
    }
    
    # FINAL SUMMARY
    print(f"\n{'='*70}")
    print(f"CLEANING PIPELINE COMPLETE: {sensor_type.upper()}")
    print(f"{'='*70}")
    print(f"Original rows:          {original_count}")
    print(f"Duplicates removed:     {cleaning_stats['duplicates_removed']}")
    print(f"Out-of-range rows:      {cleaning_stats['out_of_range_rows']}")
    print(f"Statistical anomalies:  {cleaning_stats['statistical_anomalies']}")
    print(f"Null value rows removed:{cleaning_stats['null_rows_removed']}")
    print(f"Golden dataset rows:    {cleaning_stats['golden_rows']}")
    print(f"Data retention rate:    {cleaning_stats['retention_rate']:.2f}%")
    print(f"{'='*70}\n")
    
    return df_golden, anomaly_report, all_anomalies, cleaning_stats


# ============================================================================
# SECTION 11: EXPORTING RESULTS
# ============================================================================
"""
EXPLANATION:
Saves the golden dataset and anomaly reports to files.

Exported files:
1. golden_pressure.csv - Cleaned pressure data
2. golden_temperature.csv - Cleaned temperature data
3. anomalies_pressure.json - Pressure anomalies report
4. anomalies_temperature.json - Temperature anomalies report
5. anomalies_pressure_detailed.csv - Detailed anomaly records
6. anomalies_temperature_detailed.csv - Detailed anomaly records
7. data_quality_summary.json - Overall quality metrics

This creates an auditable trail of what was cleaned and why.
"""

def export_results(
    golden_data: Dict[str, pd.DataFrame],
    anomaly_reports: Dict[str, Dict],
    all_anomalies: Dict[str, Dict]
) -> None:
    """
    Export golden datasets and anomaly reports to files.
    
    Parameters:
    -----------
    golden_data : Dict[str, pd.DataFrame]
        Golden datasets keyed by sensor type
    anomaly_reports : Dict[str, Dict]
        Anomaly reports keyed by sensor type
    all_anomalies : Dict[str, Dict]
        Detailed anomaly records
    """
    print(f"\n{'='*70}")
    print(f"EXPORTING RESULTS")
    print(f"{'='*70}\n")
    
    # Export golden datasets
    for sensor_type, df in golden_data.items():
        filepath = OUTPUT_DIR / f"golden_{sensor_type}.csv"
        df.to_csv(filepath, index=False)
        print(f"✓ Exported: {filepath}")
    
    # Export anomaly reports as JSON
    for sensor_type, report in anomaly_reports.items():
        filepath = OUTPUT_DIR / f"anomalies_{sensor_type}_report.json"
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        print(f"✓ Exported: {filepath}")
    
    # Export detailed anomalies as CSV
    for sensor_type, anomalies in all_anomalies.items():
        if anomalies["duplicates"] is not None and len(anomalies["duplicates"]) > 0:
            filepath = OUTPUT_DIR / f"anomalies_{sensor_type}_duplicates.csv"
            anomalies["duplicates"].to_csv(filepath, index=False)
            print(f"✓ Exported: {filepath}")
        
        if anomalies["out_of_range"] is not None and len(anomalies["out_of_range"]) > 0:
            filepath = OUTPUT_DIR / f"anomalies_{sensor_type}_out_of_range.csv"
            anomalies["out_of_range"].to_csv(filepath, index=False)
            print(f"✓ Exported: {filepath}")
        
        if anomalies["statistical_anomalies"] is not None and len(anomalies["statistical_anomalies"]) > 0:
            filepath = OUTPUT_DIR / f"anomalies_{sensor_type}_statistical.csv"
            anomalies["statistical_anomalies"].to_csv(filepath, index=False)
            print(f"✓ Exported: {filepath}")
    
    # Export summary statistics
    summary_filepath = OUTPUT_DIR / "data_quality_summary.txt"
    with open(summary_filepath, 'w') as f:
        f.write("DATA QUALITY SUMMARY\n")
        f.write("=" * 70 + "\n\n")
        for sensor_type, report in anomaly_reports.items():
            f.write(f"\n{sensor_type.upper()}\n")
            f.write("-" * 70 + "\n")
            metrics = report['data_quality_metrics']
            f.write(f"Original rows:              {metrics['original_rows']}\n")
            f.write(f"Golden rows:                {metrics['golden_rows']}\n")
            f.write(f"Retention rate:             {metrics['data_retained_percentage']:.2f}%\n")
            f.write(f"Total issues found:         {metrics['issues_found_count']}\n\n")
            f.write(f"Recommendations:\n")
            for rec in report['recommendations']:
                f.write(f"  - {rec}\n")
    
    print(f"✓ Exported: {summary_filepath}\n")
    print(f"✓ All results saved to: {OUTPUT_DIR}")


# ============================================================================
# SECTION 12: MAIN EXECUTION
# ============================================================================
"""
EXPLANATION:
This is the entry point when the script is run.

It:
1. Loads and cleans both pressure and temperature data
2. Generates anomaly reports
3. Exports results
4. Prints a final summary
"""

if __name__ == "__main__":
    # Run pipeline for both sensor types
    golden_pressure, report_pressure, anomalies_pressure, stats_pressure = run_cleaning_pipeline("pressure")
    golden_temperature, report_temperature, anomalies_temperature, stats_temperature = run_cleaning_pipeline("temperature")
    
    # Prepare export data
    golden_data = {
        "pressure": golden_pressure,
        "temperature": golden_temperature
    }
    
    anomaly_reports = {
        "pressure": report_pressure,
        "temperature": report_temperature
    }
    
    all_anomalies_dict = {
        "pressure": anomalies_pressure,
        "temperature": anomalies_temperature
    }
    
    # Export all results
    export_results(golden_data, anomaly_reports, all_anomalies_dict)
    
    # Print final summary
    print(f"\n\n{'='*70}")
    print(f"{'='*70}")
    print(f"PIPELINE EXECUTION COMPLETE")
    print(f"{'='*70}")
    print(f"{'='*70}\n")
    print("SUMMARY:")
    print(f"  Pressure data:    {stats_pressure['golden_rows']} golden rows ({stats_pressure['retention_rate']:.1f}% retained)")
    print(f"  Temperature data: {stats_temperature['golden_rows']} golden rows ({stats_temperature['retention_rate']:.1f}% retained)")
    print(f"\nANOMALIES FOUND:")
    print(f"  Pressure:    {stats_pressure['duplicates_removed'] + stats_pressure['out_of_range_rows'] + stats_pressure['statistical_anomalies']} issues")
    print(f"  Temperature: {stats_temperature['duplicates_removed'] + stats_temperature['out_of_range_rows'] + stats_temperature['statistical_anomalies']} issues")
    print(f"\nAll results exported to: {OUTPUT_DIR}")
    print(f"{'='*70}\n")
