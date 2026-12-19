"""Generate a documented fictional complaint dataset for offline ML training (SRS 2.5, FR-3.1 to FR-3.6).

All examples are synthetic/fictional support complaints generated solely for academic demonstration.
"""

import argparse
from pathlib import Path
import random
import pandas as pd

SUBJECTS: dict[str, list[str]] = {
    "Billing & Payments": [
        "duplicate card charge on invoice",
        "payment gateway declined my debit card",
        "unexpected monthly auto-pay deduction",
        "missing tax invoice for recent payment",
        "promo code discount not applied to bill",
        "UPI transaction settled but order still unpaid",
        "wrong subscription amount billed",
        "checkout payment failed twice",
    ],
    "Account & Login": [
        "cannot log into customer portal",
        "password reset email never arrived",
        "two-factor OTP verification failing",
        "account locked after multiple attempts",
        "session expires right after sign in",
        "unable to change registered email address",
        "employee invite link says expired",
        "profile update shows permission error",
    ],
    "Technical Issue": [
        "dashboard freezes with 500 server error",
        "file upload crashes the complaint form",
        "CSV analytics export downloads empty file",
        "knowledge base search returns blank page",
        "mobile browser layout overlaps submit button",
        "notification panel does not refresh",
        "attachments show broken preview icon",
        "webhook integration endpoint timing out",
    ],
    "Delivery & Shipping": [
        "parcel stuck in transit for five days",
        "tracking says delivered but box missing",
        "package arrived damaged at doorstep",
        "courier delivered wrong item",
        "express shipping deadline missed",
        "need to update delivery address before dispatch",
        "one item missing from multi-package order",
        "carrier rescheduled delivery repeatedly",
    ],
    "Refund & Cancellation": [
        "cancelled order still waiting for refund",
        "requesting annual plan cancellation and reversal",
        "returned item received but refund pending",
        "only partial refund credited to bank",
        "cancel order button disabled on portal",
        "bank reversal taking longer than seven days",
        "cancellation confirmation email missing",
        "charged cancellation fee inside free window",
    ],
    "Security & Fraud": [
        "unauthorized transaction on my account",
        "suspicious phishing email from support spoof",
        "password changed from unknown city",
        "unfamiliar device logged into workspace",
        "card compromised with overseas charges",
        "request immediate account freeze for fraud",
        "unknown login security alert triggered",
        "unauthorized API key created in settings",
    ],
}

OPENERS = [
    "Hello team, I am facing an issue with",
    "Need urgent help regarding",
    "Earlier today I noticed a problem:",
    "Since yesterday I have been dealing with",
    "Please investigate why there is",
    "I would like to report",
]

CLOSERS = [
    "kindly review and update me soon.",
    "please assist as soon as possible.",
    "this is affecting my work.",
    "let me know what details you need.",
    "hoping for a quick resolution.",
    "thank you for checking this.",
]


def generate_dataset(output_path: Path, samples_per_category: int = 120, seed: int = 42) -> Path:
    """Create a varied fictional CSV dataset in data/raw/."""
    rng = random.Random(seed)
    seen: set[str] = set()
    rows: list[dict[str, str]] = []

    for category, phrases in SUBJECTS.items():
        count = 0
        attempts = 0
        while count < samples_per_category and attempts < samples_per_category * 10:
            attempts += 1
            text = f"{rng.choice(OPENERS)} {rng.choice(phrases)}; {rng.choice(CLOSERS)}"
            if text in seen:
                continue
            seen.add(text)
            rows.append({"text": text, "category": category})
            count += 1

    rng.shuffle(rows)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output_path, index=False)
    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate fictional demo complaint dataset.")
    parser.add_argument("--output", type=Path, default=Path("data/raw/fictional_complaints.csv"))
    parser.add_argument("--samples-per-category", type=int, default=120)
    args = parser.parse_args()
    out = generate_dataset(args.output, samples_per_category=args.samples_per_category)
    print(f"Generated fictional dataset at {out}")
