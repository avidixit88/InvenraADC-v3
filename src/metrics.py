from __future__ import annotations

import pandas as pd

ACTIVE_STATUSES = {"RECRUITING", "ACTIVE_NOT_RECRUITING", "ENROLLING_BY_INVITATION", "NOT_YET_RECRUITING"}
LATE_PHASES = {"PHASE2", "PHASE3", "PHASE2_PHASE3"}


def target_metrics(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    d = df.copy()
    d["is_active"] = d["overall_status"].isin(ACTIVE_STATUSES)
    d["is_recruiting"] = d["overall_status"].eq("RECRUITING")
    d["has_late_phase"] = d["phases"].fillna("").apply(lambda x: any(p in x for p in LATE_PHASES))
    grouped = d.groupby("target", dropna=False).agg(
        total_trials=("nct_id", "nunique"),
        active_trials=("is_active", "sum"),
        recruiting_trials=("is_recruiting", "sum"),
        cumulative_enrollment=("enrollment_count", "sum"),
        avg_enrollment=("enrollment_count", "mean"),
        sponsor_count=("lead_sponsor", "nunique"),
        country_count=("countries", lambda s: len(set("; ".join(s.dropna()).split("; "))) if len(s.dropna()) else 0),
        late_phase_trials=("has_late_phase", "sum"),
        latest_update=("last_update_posted", "max"),
        earliest_start=("start_date", "min"),
    ).reset_index()
    grouped["heat_score"] = (
        grouped["active_trials"] * 3
        + grouped["recruiting_trials"] * 4
        + grouped["late_phase_trials"] * 5
        + grouped["sponsor_count"] * 1.5
        + grouped["country_count"] * 0.5
        + (grouped["cumulative_enrollment"] / 100).clip(upper=25)
    ).round(1)
    return grouped.sort_values("heat_score", ascending=False)


def phase_distribution(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["phases", "count"])
    exploded = df.assign(phases=df["phases"].replace("", "UNKNOWN")).copy()
    return exploded.groupby("phases").size().reset_index(name="count").sort_values("count", ascending=False)


def status_distribution(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["overall_status", "count"])
    return df.groupby("overall_status").size().reset_index(name="count").sort_values("count", ascending=False)
