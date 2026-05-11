#!/usr/bin/env python3

import pandas as pd
from pathlib import Path

DATA_DIR = Path("/Users/alborz/DevSpace/AI Cours Formation IA/Data")

def test_load():
    pressure_path = DATA_DIR / "capteurs_pression.tsv"
    print(f"Pressure file exists: {pressure_path.exists()}")

    if pressure_path.exists():
        df = pd.read_csv(pressure_path, sep="\t")
        print("Pressure columns:", df.columns.tolist())
        print("First 3 rows:")
        print(df.head(3))

    temp_path = DATA_DIR / "capteurs_temperature.csv"
    print(f"Temperature file exists: {temp_path.exists()}")

    if temp_path.exists():
        df = pd.read_csv(temp_path, sep=";")
        print("Temperature columns:", df.columns.tolist())
        print("First 3 rows:")
        print(df.head(3))

if __name__ == "__main__":
    test_load()