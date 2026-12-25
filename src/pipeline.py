from pathlib import Path

import pandas as pd
from pandera.errors import SchemaErrors

from src.schemas import HarvestRecordSchema
from src.validation import generate_validation_report, validate_harvest_data


def run_validation_pipeline(df: pd.DataFrame):

    # Step 1: Validate the structure using Pandera
    try:
        HarvestRecordSchema.validate(df, lazy=True)

    except SchemaErrors as exc:
        raise ValueError(f"Schema validation failed:\n{exc.failure_cases}") from exc

    # Step 2: Apply business validation rules
    validated_df = validate_harvest_data(df)

    # Step 3: Separate records
    loaded_df = validated_df[validated_df["validation_status"] == "LOADED"].copy()

    corrected_df = validated_df[validated_df["validation_status"] == "CORRECTED"].copy()

    set_aside_df = validated_df[validated_df["validation_status"] == "SET_ASIDE"].copy()

    # Step 4: Generate report
    report_df = generate_validation_report(validated_df)

    # Step 5: Check reconciliation
    if not report_df["reconciled"].all():
        raise ValueError("Row reconciliation failed!")

    # Step 6: Combine LOADED and CORRECTED records
    validated_output = pd.concat([loaded_df, corrected_df], ignore_index=True)

    # Step 7: Save output CSV files
    output_dir = Path("data/staged")
    output_dir.mkdir(parents=True, exist_ok=True)

    validated_output.to_csv(output_dir / "validated_transactions.csv", index=False)

    set_aside_df.to_csv(output_dir / "set_aside_transactions.csv", index=False)

    # Step 8: Return results
    return {
        "all_records": validated_df,
        "loaded": loaded_df,
        "corrected": corrected_df,
        "set_aside": set_aside_df,
        "report": report_df,
    }


if __name__ == "__main__":
    # Load the already-staged transactions
    df = pd.read_csv("data/staged/staged_transactions.csv")

    results = run_validation_pipeline(df)

    print("\nVALIDATION SUMMARY")
    print("Total records:", len(results["all_records"]))
    print("Loaded:", len(results["loaded"]))
    print("Corrected:", len(results["corrected"]))
    print("Set aside:", len(results["set_aside"]))

    print("\nEXPORTED FILES")
    print("Validated records:", len(results["loaded"]) + len(results["corrected"]))
    print("Set-aside records:", len(results["set_aside"]))

    print("\nFILE RECONCILIATION")
    print(results["report"].to_string(index=False))
