from __future__ import annotations

from pathlib import Path
from typing import Dict

import pandas as pd
from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    text,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

BASE_DIR = Path(__file__).parent
DATA_DIR = Path("/Users/alborz/DevSpace/AI Cours Formation IA/Data")
DATA_FILES = {
    "pressure": DATA_DIR / "capteurs_pression.tsv",
    "temperature": DATA_DIR / "capteurs_temperature.csv",
    "machine_sql": DATA_DIR / "machine.sql",
    "incidents": DATA_DIR / "releves_incidents.csv",
}

DB_URL = "sqlite:///indusense.db"

Base = declarative_base()


class Machine(Base):
    __tablename__ = "machine"

    machine_code = Column(String(16), primary_key=True)
    commissioning_date = Column(DateTime, nullable=False)
    max_daily_capacity = Column(Integer, nullable=False)
    model = Column(String(32), nullable=False)
    production_line = Column(String(16), nullable=False)
    location = Column(String(16), nullable=False)
    criticality = Column(String(8), nullable=False)

    sensors = relationship("Sensor", back_populates="machine", cascade="all, delete-orphan")
    incidents = relationship("Incident", back_populates="machine", cascade="all, delete-orphan")


class Sensor(Base):
    __tablename__ = "sensors"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    machine_id = Column(String(16), ForeignKey("machine.machine_code"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    type = Column(String(100), nullable=False)  # 'pressure' or 'temperature'
    value = Column(Float, nullable=False)

    machine = relationship("Machine", back_populates="sensors")


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(String(16), primary_key=True)  # e.g., INC-000192
    date = Column(DateTime, nullable=True)
    time = Column(String(10), nullable=True)  # HH:MM format
    operator_name = Column(String(100), nullable=True)
    machine_id = Column(String(16), ForeignKey("machine.machine_code"), nullable=False)
    severity = Column(Integer, nullable=True)
    operator_badge = Column(String(16), nullable=True)
    comment = Column(String(500), nullable=True)
    shift = Column(String(20), nullable=True)

    machine = relationship("Machine", back_populates="incidents")


def install_instructions() -> str:
    return "uv add sqlalchemy pandas"


def load_data() -> Dict[str, pd.DataFrame]:
    data: Dict[str, pd.DataFrame] = {}

    if not DATA_FILES["pressure"].exists() or not DATA_FILES["temperature"].exists() or not DATA_FILES["incidents"].exists():
        raise FileNotFoundError(
            f"One or more data files are missing. Expected in {DATA_DIR}: capteurs_pression.tsv, capteurs_temperature.csv, releves_incidents.csv, machine.sql"
        )

    # Pressure data: tab-separated
    data["pressure"] = pd.read_csv(DATA_FILES["pressure"], sep="\t")
    # Temperature data: semicolon-separated
    data["temperature"] = pd.read_csv(DATA_FILES["temperature"], sep=";")
    # Incidents data: comma-separated
    data["incidents"] = pd.read_csv(DATA_FILES["incidents"], sep=",")

    if DATA_FILES["machine_sql"].exists():
        data["machine_sql"] = pd.DataFrame({"sql": [DATA_FILES["machine_sql"].read_text()]})
    else:
        data["machine_sql"] = pd.DataFrame({"sql": []})

    return data


def inspect_dataframe(name: str, df: pd.DataFrame) -> pd.DataFrame:
    print(f"\n=== Inspecting {name} ===")
    print(df.head(5).to_string(index=False))
    print("\nColumns and dtypes:")
    print(df.dtypes)
    print("\nMissing values by column:")
    print(df.isna().sum())
    print("\nShape:", df.shape)
    return df


def remove_duplicates(df: pd.DataFrame, name: str) -> pd.DataFrame:
    before = len(df)
    deduped = df.drop_duplicates().reset_index(drop=True)
    after = len(deduped)
    print(f"{name}: dropped {before - after} duplicate rows")
    return deduped


def detect_anomalies(
    pressure_df: pd.DataFrame,
    temperature_df: pd.DataFrame,
) -> Dict[str, pd.DataFrame]:
    anomalies: Dict[str, pd.DataFrame] = {}

    if "pressure" in pressure_df.columns:
        anomalies["pressure"] = pressure_df[(pressure_df["pressure"] <= 0) | (pressure_df["pressure"] > 500)]
    else:
        anomalies["pressure"] = pd.DataFrame()

    temp_col = "temperature" if "temperature" in temperature_df.columns else temperature_df.columns[0]
    anomalies["temperature"] = temperature_df[(temperature_df[temp_col] < -50) | (temperature_df[temp_col] > 100)]

    anomalies["missing_machine_id"] = pd.DataFrame()
    if "machine_id" in temperature_df.columns:
        anomalies["missing_machine_id"] = temperature_df[temperature_df["machine_id"].isna()]

    return anomalies


def create_database(engine_url: str = DB_URL) -> None:
    engine = create_engine(engine_url)
    Base.metadata.create_all(engine)
    print(f"Created database schema at {engine_url}")
    return engine


def load_machine_data(engine, machine_sql_path: Path) -> None:
    """Create machine table using SQLAlchemy (skip PostgreSQL-specific SQL)."""
    # Since machine.sql is PostgreSQL-specific, we'll create the table via SQLAlchemy
    # and potentially load sample data later if needed
    print("Machine table will be created via SQLAlchemy schema")
    # If you have machine data to insert, add it here


def load_sensor_data(engine, pressure_df: pd.DataFrame, temperature_df: pd.DataFrame) -> None:
    """Load sensor data into the database."""
    from sqlalchemy.orm import sessionmaker

    Session = sessionmaker(bind=engine)
    session = Session()

    try:
        sensor_id = 1  # Auto-incrementing ID

        # Load pressure sensors
        for _, row in pressure_df.iterrows():
            machine_id = str(row.get('machine_id', '')).replace('MACH_', 'MACH-')  # Normalize
            sensor = Sensor(
                id=sensor_id,
                machine_id=machine_id,
                timestamp=pd.to_datetime(row.get('timestamp')),
                type='pressure',
                value=float(row.get('pressure_bar', 0))
            )
            session.add(sensor)
            sensor_id += 1

        # Load temperature sensors
        for _, row in temperature_df.iterrows():
            machine_id = str(row.get('machine_id', ''))
            sensor = Sensor(
                id=sensor_id,
                machine_id=machine_id,
                timestamp=pd.to_datetime(row.get('timestamp')),
                type='temperature',
                value=float(row.get('temperature', 0))
            )
            session.add(sensor)
            sensor_id += 1

        session.commit()
        print(f"Loaded {sensor_id - 1} sensor records")

    except Exception as e:
        session.rollback()
        print(f"Error loading sensor data: {e}")
    finally:
        session.close()


def load_incidents_data(engine, incidents_df: pd.DataFrame) -> None:
    """Load incidents data into the database."""
    from sqlalchemy.orm import sessionmaker

    Session = sessionmaker(bind=engine)
    session = Session()

    try:
        for _, row in incidents_df.iterrows():
            # Combine date and time into datetime
            date_str = str(row.get('date', ''))
            time_str = str(row.get('time', ''))
            datetime_str = f"{date_str} {time_str}" if time_str else date_str
            dt = pd.to_datetime(datetime_str) if datetime_str.strip() else None

            incident = Incident(
                id=str(row.get('incident_id', '')),
                date=dt,
                time=time_str,
                operator_name=str(row.get('operator_name', '')),
                machine_id=str(row.get('machine_id', '')),
                severity=int(row.get('severity', 0)) if pd.notna(row.get('severity')) else None,
                operator_badge=str(row.get('operator_badge', '')),
                comment=str(row.get('comment', '')),
                shift=str(row.get('shift', ''))
            )
            session.add(incident)

        session.commit()
        print(f"Loaded {len(incidents_df)} incident records")

    except Exception as e:
        session.rollback()
        print(f"Error loading incidents data: {e}")
    finally:
        session.close()


def main() -> None:
    print("Installation instructions:")
    print(install_instructions())

    try:
        data = load_data()
    except FileNotFoundError as exc:
        print(exc)
        return

    pressure = inspect_dataframe("pressure", data["pressure"])
    temperature = inspect_dataframe("temperature", data["temperature"])
    incidents = inspect_dataframe("incidents", data["incidents"])

    pressure = remove_duplicates(pressure, "pressure")
    temperature = remove_duplicates(temperature, "temperature")
    incidents = remove_duplicates(incidents, "incidents")

    anomalies = detect_anomalies(pressure, temperature)
    print("\n=== Problematic rows ===")
    for name, df in anomalies.items():
        print(f"\n{name} anomalies ({len(df)} rows):")
        if df.empty:
            print("None")
        else:
            print(df.to_string(index=False))

    # Database operations
    engine = create_database()
    load_machine_data(engine, DATA_FILES["machine_sql"])
    load_sensor_data(engine, pressure, temperature)
    load_incidents_data(engine, incidents)

    print("\n=== Database setup complete ===")
    print("You can now query the data using SQLAlchemy ORM or raw SQL")


if __name__ == "__main__":
    main()
