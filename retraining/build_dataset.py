# retraining/build_dataset.py — reads the ticket JSONs in tickets/ and produces training_data.csv.
# All tickets go into training — there is no train/test split here because this is used
# for retraining the model on feedback data where we want every example to count.
# Use build_dataset_test.py instead if you need a held-out test set for evaluation.

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.features import load_tickets

TRAIN_OUTPUT = "training_data.csv"

def main():
    df = load_tickets()

    if df.empty:
        print("No usable tickets found — nothing to build.")
        return

    # Just printing the sum of usable routine and non-routine tickets
    print(f"Total usable tickets: {len(df)} ({df['status'].sum()} Routine, {(df['status'] == 0).sum()} Non-Routine)")

    # Saves the files to file_paths and index=False stops useless row numbers
    df.to_csv(TRAIN_OUTPUT, index=False)

    print(f"Train: {len(df)} rows → {TRAIN_OUTPUT}")

if __name__ == "__main__":
    main()
