
from datetime import date
from getpass import getpass

from mifitness_analyzer.application.activity_catalog import ActivityCatalog
from mifitness_analyzer.application.swimming_workflow import SwimmingActivityWorkflow
from mifitness_analyzer.core.date_utils import parse_date
from mifitness_analyzer.services.mi_fitness_client import MiFitnessClient


def main():
    target_date = parse_date("16/12/2026")

    client = MiFitnessClient(password_provider=getpass)
    catalog = ActivityCatalog(client)
    workflow = SwimmingActivityWorkflow(client)

    activities = catalog.for_date(target_date)

    swimming_activities = [
        activity
        for activity in activities
        if activity.sport.strip().casefold() in {"swim", "swimming"}
    ]

    if len(swimming_activities) != 1:
        raise RuntimeError(
            f"Attesa una sola attività di nuoto, trovate: "
            f"{len(swimming_activities)}"
        )

    activity = swimming_activities[0]
    source_activity = catalog.source_for(activity.activity_id)
    decoded = workflow.decode(activity, source_activity)

    records = [
        record for record in decoded.records
        if record.flag == 0
    ]

    print(f"\nAttività: {activity.start_time:%d/%m/%Y %H:%M}")
    print(f"Durata dichiarata: {activity.duration_seconds} s")
    print(f"Vasche decodificate: {len(records)}")
    print(f"Distanza: {sum(r.distance_meters or 0 for r in records)} m")
    print()
    print(
        f"{'#':>3} {'T relativo':>10} {'Delta':>7} "
        f"{'Durata passo':>12} {'SWOLF':>7} "
        f"{'Metri':>6} {'Bracciate':>10}"
    )
    print("-" * 75)

    previous_timestamp = None

    for index, record in enumerate(records, start=1):
        relative_time = record.timestamp - decoded.header.timestamp

        delta = (
            record.timestamp - previous_timestamp
            if previous_timestamp is not None
            else None
        )

        duration = (
            record.pace * record.distance_meters / 100
            if record.pace is not None
            and record.distance_meters is not None
            else None
        )

        print(
            f"{index:>3} "
            f"{relative_time:>10} "
            f"{delta if delta is not None else '-':>7} "
            f"{duration if duration is not None else '-':>12} "
            f"{record.swolf if record.swolf is not None else '-':>7} "
            f"{record.distance_meters if record.distance_meters is not None else '-':>6} "
            f"{record.strokes if record.strokes is not None else '-':>10}"
        )

        previous_timestamp = record.timestamp


if __name__ == "__main__":
    main()
