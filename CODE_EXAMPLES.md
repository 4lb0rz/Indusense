# CODE EXAMPLES - Using the Golden Datasets

This file contains practical Python code examples for working with the cleaned data.

---

## Example 1: Loading and Inspecting Data

### Basic Loading
```python
import pandas as pd
import numpy as np

# Load the cleaned datasets
df_pressure = pd.read_csv('golden_data/golden_pressure.csv')
df_temperature = pd.read_csv('golden_data/golden_temperature.csv')

# Check shape
print(f"Pressure shape: {df_pressure.shape}")      # (65398, 3)
print(f"Temperature shape: {df_temperature.shape}")  # (51358, 3)

# View first few rows
print("\nPressure Data:")
print(df_pressure.head())

print("\nTemperature Data:")
print(df_temperature.head())
```

### Data Types and Info
```python
# Check data types
print(df_pressure.dtypes)
print(df_temperature.dtypes)

# Detailed info
print(df_pressure.info())
print(df_temperature.info())

# Statistical summary
print(df_pressure.describe())
print(df_temperature.describe())
```

---

## Example 2: Data Validation

### Verify No Duplicates
```python
# Check for any remaining duplicates
pressure_dups = df_pressure.duplicated().sum()
temperature_dups = df_temperature.duplicated().sum()

print(f"Pressure duplicates: {pressure_dups}")        # Should be 0
print(f"Temperature duplicates: {temperature_dups}")  # Should be 0

# Check for nulls
print(f"Pressure nulls: {df_pressure.isna().sum().sum()}")        # Should be 0
print(f"Temperature nulls: {df_temperature.isna().sum().sum()}")  # Should be 0
```

### Check Value Ranges
```python
# Verify ranges are as expected
print(f"Pressure range: {df_pressure['pressure_bar'].min():.2f} to {df_pressure['pressure_bar'].max():.2f} bar")
# Expected: ~161 to ~219 bar

print(f"Temperature range: {df_temperature['temperature'].min():.2f} to {df_temperature['temperature'].max():.2f}°C")
# Expected: ~29 to ~135°C (without anomalies would be lower)
```

---

## Example 3: Merging Pressure and Temperature

### Synchronize by Machine and Timestamp
```python
import pandas as pd

# Load data
df_pressure = pd.read_csv('golden_data/golden_pressure.csv')
df_temperature = pd.read_csv('golden_data/golden_temperature.csv')

# Convert timestamps to datetime (if not already)
df_pressure['timestamp'] = pd.to_datetime(df_pressure['timestamp'])
df_temperature['timestamp'] = pd.to_datetime(df_temperature['timestamp'])

# Merge on machine_id and timestamp
df_combined = pd.merge(
    df_pressure,
    df_temperature,
    on=['machine_id', 'timestamp'],
    how='inner'  # Keep only rows present in both
)

print(f"Combined shape: {df_combined.shape}")
print(df_combined.head())

# Now you have synchronized readings:
# machine_id | timestamp | pressure_bar | temperature
```

### Different Merge Types
```python
# Inner join - only rows in both datasets (most conservative)
df_inner = pd.merge(df_pressure, df_temperature, on=['machine_id', 'timestamp'], how='inner')
print(f"Inner join: {len(df_inner)} rows")

# Left join - keep all pressure rows, match temperature if available
df_left = pd.merge(df_pressure, df_temperature, on=['machine_id', 'timestamp'], how='left')
print(f"Left join: {len(df_left)} rows")

# Right join - keep all temperature rows, match pressure if available
df_right = pd.merge(df_pressure, df_temperature, on=['machine_id', 'timestamp'], how='right')
print(f"Right join: {len(df_right)} rows")

# Outer join - keep all rows, match where possible
df_outer = pd.merge(df_pressure, df_temperature, on=['machine_id', 'timestamp'], how='outer')
print(f"Outer join: {len(df_outer)} rows")
```

---

## Example 4: Basic Statistics and Analysis

### Summary Statistics
```python
# Pressure statistics by machine
print("PRESSURE STATISTICS BY MACHINE:")
print(df_pressure.groupby('machine_id')['pressure_bar'].agg([
    'count',      # Number of readings
    'mean',       # Average
    'std',        # Standard deviation
    'min',        # Minimum
    'max'         # Maximum
]))

print("\nTEMPERATURE STATISTICS BY MACHINE:")
print(df_temperature.groupby('machine_id')['temperature'].agg([
    'count',
    'mean',
    'std',
    'min',
    'max'
]))
```

### Correlation Analysis
```python
# Merge data first
df_combined = pd.merge(df_pressure, df_temperature, 
                       on=['machine_id', 'timestamp'])

# Check correlation between pressure and temperature
correlation = df_combined['pressure_bar'].corr(df_combined['temperature'])
print(f"Correlation (pressure vs temperature): {correlation:.3f}")

# Correlation per machine
for machine in df_combined['machine_id'].unique():
    subset = df_combined[df_combined['machine_id'] == machine]
    corr = subset['pressure_bar'].corr(subset['temperature'])
    print(f"{machine}: {corr:.3f}")
```

---

## Example 5: Time Series Analysis

### Time-Based Grouping
```python
import pandas as pd
import matplotlib.pyplot as plt

# Load and convert timestamp
df_pressure = pd.read_csv('golden_data/golden_pressure.csv')
df_pressure['timestamp'] = pd.to_datetime(df_pressure['timestamp'])

# Set timestamp as index
df_pressure = df_pressure.set_index('timestamp')

# Group by hour
hourly_mean = df_pressure.groupby(pd.Grouper(freq='H'))['pressure_bar'].agg(['mean', 'std', 'count'])
print("Hourly average pressure:")
print(hourly_mean.head(10))

# Group by day
daily_mean = df_pressure.groupby(pd.Grouper(freq='D'))['pressure_bar'].agg(['mean', 'std', 'count'])
print("\nDaily average pressure:")
print(daily_mean.head(10))

# Group by week
weekly_mean = df_pressure.groupby(pd.Grouper(freq='W'))['pressure_bar'].agg(['mean', 'std'])
print("\nWeekly average pressure:")
print(weekly_mean)
```

### Trend Analysis
```python
# Calculate rolling average (smoothing)
df_pressure['pressure_rolling_24h'] = df_pressure['pressure_bar'].rolling(window=24).mean()
df_pressure['pressure_rolling_7d'] = df_pressure['pressure_bar'].rolling(window=24*7).mean()

# Detect spikes/drops
df_pressure['pressure_change'] = df_pressure['pressure_bar'].diff()
spikes = df_pressure[df_pressure['pressure_change'].abs() > 10]
print(f"Pressure changes > 10 bar: {len(spikes)} occurrences")
print(spikes.head())

# Find sustained high/low periods
df_pressure['high_period'] = df_pressure['pressure_bar'] > 200  # Above 200 bar
df_pressure['low_period'] = df_pressure['pressure_bar'] < 170   # Below 170 bar

high_count = df_pressure['high_period'].sum()
low_count = df_pressure['low_period'].sum()
print(f"\nReadings above 200 bar: {high_count}")
print(f"Readings below 170 bar: {low_count}")
```

---

## Example 6: Visualization

### Basic Plots
```python
import pandas as pd
import matplotlib.pyplot as plt

df_pressure = pd.read_csv('golden_data/golden_pressure.csv')
df_pressure['timestamp'] = pd.to_datetime(df_pressure['timestamp'])

# Line plot
plt.figure(figsize=(14, 6))
plt.plot(df_pressure['timestamp'], df_pressure['pressure_bar'])
plt.xlabel('Time')
plt.ylabel('Pressure (bar)')
plt.title('Pressure Over Time')
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

# Histogram
plt.figure(figsize=(10, 5))
plt.hist(df_pressure['pressure_bar'], bins=50, edgecolor='black')
plt.xlabel('Pressure (bar)')
plt.ylabel('Frequency')
plt.title('Distribution of Pressure Values')
plt.show()

# Box plot by machine
plt.figure(figsize=(12, 6))
df_pressure.boxplot(column='pressure_bar', by='machine_id')
plt.ylabel('Pressure (bar)')
plt.title('Pressure Distribution by Machine')
plt.show()
```

### Comparison Plots
```python
import pandas as pd
import matplotlib.pyplot as plt

df_combined = pd.merge(
    pd.read_csv('golden_data/golden_pressure.csv'),
    pd.read_csv('golden_data/golden_temperature.csv'),
    on=['machine_id', 'timestamp']
)

# Scatter plot
plt.figure(figsize=(10, 6))
plt.scatter(df_combined['pressure_bar'], df_combined['temperature'], alpha=0.5)
plt.xlabel('Pressure (bar)')
plt.ylabel('Temperature (°C)')
plt.title('Pressure vs Temperature')
plt.show()

# Subplots for each machine
machines = df_combined['machine_id'].unique()[:4]  # First 4 machines
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

for idx, machine in enumerate(machines):
    ax = axes[idx // 2, idx % 2]
    data = df_combined[df_combined['machine_id'] == machine]
    ax.scatter(data['pressure_bar'], data['temperature'], alpha=0.5)
    ax.set_xlabel('Pressure (bar)')
    ax.set_ylabel('Temperature (°C)')
    ax.set_title(f'{machine}')

plt.tight_layout()
plt.show()
```

---

## Example 7: Machine Learning Preparation

### Create Features for Modeling
```python
import pandas as pd
import numpy as np

df = pd.read_csv('golden_data/golden_pressure.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'])
df = df.sort_values('timestamp')

# Lag features (previous values)
for lag in [1, 2, 3, 24]:  # 1, 2, 3 hours and 1 day
    df[f'pressure_lag{lag}'] = df.groupby('machine_id')['pressure_bar'].shift(lag)

# Rolling statistics
for window in [6, 12, 24]:  # 6, 12, and 24 hour windows
    df[f'pressure_rolling_mean_{window}'] = df.groupby('machine_id')['pressure_bar'].rolling(window).mean().reset_index(0, drop=True)
    df[f'pressure_rolling_std_{window}'] = df.groupby('machine_id')['pressure_bar'].rolling(window).std().reset_index(0, drop=True)

# Time features
df['hour'] = df['timestamp'].dt.hour
df['day_of_week'] = df['timestamp'].dt.dayofweek
df['day_of_month'] = df['timestamp'].dt.day

# Remove rows with NaN from lag features
df = df.dropna()

print(f"Features created. New shape: {df.shape}")
print(f"Columns: {df.columns.tolist()}")

# Example: Prepare for sklearn
X = df.drop(['timestamp', 'machine_id', 'pressure_bar'], axis=1)
y = df['pressure_bar']

# Train-test split
from sklearn.model_selection import train_test_split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

print(f"X_train: {X_train.shape}, X_test: {X_test.shape}")
```

### Anomaly Detection Training
```python
import pandas as pd
from sklearn.ensemble import IsolationForest

# Load clean data and anomalies
df_clean = pd.read_csv('golden_data/golden_temperature.csv')
df_anomalies = pd.read_csv('golden_data/anomalies_temperature_statistical.csv')

# Create labels: 0 = normal, 1 = anomaly
df_train = df_clean.copy()
df_train['is_anomaly'] = 0

for idx, row in df_anomalies.iterrows():
    # Find matching row in original data
    match = df_train[
        (df_train['machine_id'] == row['machine_id']) &
        (df_train['timestamp'] == row['timestamp'])
    ]
    if not match.empty:
        df_train.loc[match.index, 'is_anomaly'] = 1

# Train anomaly detector
X = df_train[['temperature']].values
y = df_train['is_anomaly'].values

model = IsolationForest(contamination=0.226)  # 22.6% anomalies in training
model.fit(X)

# Predict on new data
predictions = model.predict(X)
anomaly_scores = model.score_samples(X)

print(f"Anomalies detected: {(predictions == -1).sum()}")
print(f"Anomaly scores range: {anomaly_scores.min():.3f} to {anomaly_scores.max():.3f}")
```

---

## Example 8: Data Quality Checks

### Load and Review Anomaly Reports
```python
import json
import pandas as pd

# Load JSON reports
with open('golden_data/anomalies_pressure_report.json', 'r') as f:
    pressure_report = json.load(f)

with open('golden_data/anomalies_temperature_report.json', 'r') as f:
    temperature_report = json.load(f)

# Print key metrics
print("PRESSURE DATA QUALITY:")
print(f"  Original rows: {pressure_report['data_quality_metrics']['original_rows']}")
print(f"  Golden rows: {pressure_report['data_quality_metrics']['golden_rows']}")
print(f"  Retention: {pressure_report['data_quality_metrics']['data_retained_percentage']:.2f}%")
print(f"  Issues: {pressure_report['data_quality_metrics']['issues_found_count']}")
print(f"  Status: {pressure_report['recommendations'][0]}")

print("\nTEMPERATURE DATA QUALITY:")
print(f"  Original rows: {temperature_report['data_quality_metrics']['original_rows']}")
print(f"  Golden rows: {temperature_report['data_quality_metrics']['golden_rows']}")
print(f"  Retention: {temperature_report['data_quality_metrics']['data_retained_percentage']:.2f}%")
print(f"  Issues: {temperature_report['data_quality_metrics']['issues_found_count']}")
print(f"  Status: {temperature_report['recommendations'][0]}")

# Load CSV with detailed anomalies
df_temp_anomalies = pd.read_csv('golden_data/anomalies_temperature_statistical.csv')
print(f"\nTemperature anomalies details:")
print(f"  Count: {len(df_temp_anomalies)}")
print(f"  Temperature range: {df_temp_anomalies['temperature'].min():.2f} to {df_temp_anomalies['temperature'].max():.2f}°C")
print(f"\nSample anomalies:")
print(df_temp_anomalies.head(10))
```

---

## Example 9: Export Results

### Save Processed Data
```python
import pandas as pd

# Load, process, and save
df = pd.read_csv('golden_data/golden_pressure.csv')

# Process...
df['timestamp'] = pd.to_datetime(df['timestamp'])
df['hour'] = df['timestamp'].dt.hour

# Save to new format
df.to_csv('pressure_processed.csv', index=False)
df.to_parquet('pressure_processed.parquet')  # Faster for large files
df.to_json('pressure_processed.json', orient='records')

print("Data saved to:")
print("  - pressure_processed.csv")
print("  - pressure_processed.parquet")
print("  - pressure_processed.json")
```

### Generate Custom Report
```python
import pandas as pd
import json

df_pressure = pd.read_csv('golden_data/golden_pressure.csv')
df_temperature = pd.read_csv('golden_data/golden_temperature.csv')

# Create custom report
report = {
    'generated': pd.Timestamp.now().isoformat(),
    'pressure': {
        'row_count': len(df_pressure),
        'mean': float(df_pressure['pressure_bar'].mean()),
        'std': float(df_pressure['pressure_bar'].std()),
        'min': float(df_pressure['pressure_bar'].min()),
        'max': float(df_pressure['pressure_bar'].max()),
    },
    'temperature': {
        'row_count': len(df_temperature),
        'mean': float(df_temperature['temperature'].mean()),
        'std': float(df_temperature['temperature'].std()),
        'min': float(df_temperature['temperature'].min()),
        'max': float(df_temperature['temperature'].max()),
    }
}

# Save report
with open('custom_report.json', 'w') as f:
    json.dump(report, f, indent=2)

print("Custom report saved!")
```

---

## Example 10: Complete Pipeline Example

### End-to-End Analysis
```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, r2_score

print("="*60)
print("COMPLETE DATA PIPELINE EXAMPLE")
print("="*60)

# 1. LOAD DATA
print("\n1. Loading data...")
df_pressure = pd.read_csv('golden_data/golden_pressure.csv')
df_temperature = pd.read_csv('golden_data/golden_temperature.csv')
print(f"   Pressure: {df_pressure.shape[0]} rows")
print(f"   Temperature: {df_temperature.shape[0]} rows")

# 2. CONVERT TIMESTAMPS
print("\n2. Converting timestamps...")
df_pressure['timestamp'] = pd.to_datetime(df_pressure['timestamp'])
df_temperature['timestamp'] = pd.to_datetime(df_temperature['timestamp'])

# 3. MERGE DATA
print("\n3. Merging datasets...")
df = pd.merge(df_pressure, df_temperature, 
              on=['machine_id', 'timestamp'], how='inner')
print(f"   Combined: {df.shape[0]} synchronized readings")

# 4. CREATE FEATURES
print("\n4. Creating features...")
df = df.sort_values('timestamp')
df['hour'] = df['timestamp'].dt.hour
df['day'] = df['timestamp'].dt.day

# Lag features
for lag in [1, 3, 6]:
    df[f'temp_lag{lag}'] = df.groupby('machine_id')['temperature'].shift(lag)

df = df.dropna()
print(f"   Features created, {df.shape[1]} columns")

# 5. TRAIN MODEL
print("\n5. Training predictive model...")
X = df[['temperature', 'hour', 'day', 'temp_lag1', 'temp_lag3', 'temp_lag6']]
y = df['pressure_bar']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)

model = RandomForestRegressor(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# 6. EVALUATE
print("\n6. Evaluating model...")
y_pred = model.predict(X_test)
rmse = np.sqrt(mean_squared_error(y_test, y_pred))
r2 = r2_score(y_test, y_pred)

print(f"   RMSE: {rmse:.3f} bar")
print(f"   R² Score: {r2:.3f}")

# 7. PLOT RESULTS
print("\n7. Plotting results...")
plt.figure(figsize=(10, 5))
plt.scatter(y_test, y_pred, alpha=0.5)
plt.plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 'r--', lw=2)
plt.xlabel('Actual Pressure (bar)')
plt.ylabel('Predicted Pressure (bar)')
plt.title('Random Forest: Actual vs Predicted Pressure')
plt.show()

print("\n" + "="*60)
print("PIPELINE COMPLETE!")
print("="*60)
```

---

## 📚 Common Imports for Data Analysis

```python
# Data manipulation
import pandas as pd
import numpy as np

# Visualization
import matplotlib.pyplot as plt
import seaborn as sns

# Machine Learning
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor, IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error, r2_score

# Statistics
from scipy import stats

# Time series
import datetime
from dateutil import parser

# JSON/Data formats
import json
import pickle
```

---

**Ready to code?** Pick an example above and start exploring your golden dataset!
