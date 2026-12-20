
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data.preprocessing import (
    extract_property_data,
    preprocess_properties,
)

from src.data.validation import validate_properties


def main():
    project_root = Path(__file__).resolve().parents[1]
    output_dir = project_root / "data" / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Extracting properties from PostgreSQL...")

    raw_data = extract_property_data()

    print(f"Extracted {len(raw_data)} properties.")

    print("Running data validation...")

    validation_report = validate_properties(raw_data)

    print("Preprocessing property data...")

    processed_data = preprocess_properties(raw_data)

    # Save separate outputs. Original data is preserved.
    raw_data.to_csv(
        output_dir / "properties_raw.csv",
        index=False,
    )

    processed_data.to_csv(
        output_dir / "properties_processed.csv",
        index=False,
    )

    validation_report.to_csv(
        output_dir / "data_quality_report.csv",
        index=False,
    )

    print("\nData pipeline completed.")

    print(f"Raw records: {len(raw_data)}")
    print(f"Processed records: {len(processed_data)}")
    print(f"Validation issues: {len(validation_report)}")

    if not validation_report.empty:
        print("\nIssues by severity:")
        print(validation_report["severity"].value_counts())

        print("\nIssues by type:")
        print(validation_report["issue_type"].value_counts())

    print(f"\nOutput directory: {output_dir.resolve()}")


if __name__ == "__main__":
    main()
