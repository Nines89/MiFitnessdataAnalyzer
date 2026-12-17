
from getpass import getpass

from statistics import linear_regression, median

from mifitness_analyzer.application.activity_catalog import ActivityCatalog
from mifitness_analyzer.application.swimming_workflow import SwimmingActivityWorkflow
from mifitness_analyzer.core.date_utils import parse_date
from mifitness_analyzer.services.mi_fitness_client import MiFitnessClient


def main():
    target_date = parse_date("13/12/2026")  #16/12/2026

    client = MiFitnessClient(password_provider=getpass)
    catalog = ActivityCatalog(client)
    workflow = SwimmingActivityWorkflow(client)

    activities = catalog.for_date(target_date)

    swimming_activities = [
        activity for activity in activities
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

    # Vasche seguite da un recupero: non utilizzabili
    # per calibrare il tempo di nuoto.
    # rest_after = {8, 10, 12, 14, 16, 20, 24, 28, 32, 36}
    rest_after = set()

    print("\nVerifica delle soglie di rilevamento")
    print("-" * 75)

    thresholds = [30, 32, 34, 35, 36, 38, 40, 45]

    for threshold in thresholds:
        true_positive = 0
        false_positive = 0
        false_negative = 0
        true_negative = 0

        for number, record in enumerate(records, start=1):
            duration = record.pace * record.distance_meters / 100

            actual_rest = number in rest_after
            predicted_rest = duration > threshold

            if actual_rest and predicted_rest:
                true_positive += 1
            elif not actual_rest and predicted_rest:
                false_positive += 1
            elif actual_rest and not predicted_rest:
                false_negative += 1
            else:
                true_negative += 1

        print(
            f"Soglia > {threshold:2d}s | "
            f"VP={true_positive:2d} | "
            f"FP={false_positive:2d} | "
            f"FN={false_negative:2d} | "
            f"VN={true_negative:2d}"
        )


    clean_data = []

    for number, record in enumerate(records, start=1):
        if number in rest_after:
            continue

        if (
            record.strokes is None
            or record.pace is None
            or record.distance_meters is None
            or record.distance_meters <= 0
        ):
            continue

        duration = record.pace * record.distance_meters / 100

        clean_data.append((number, record.strokes, duration))

    if len(clean_data) < 3:
        raise RuntimeError("Campioni insufficienti per la regressione")

    strokes = [item[1] for item in clean_data]
    durations = [item[2] for item in clean_data]


    sorted_durations = sorted(durations)

    mean_duration = sum(durations) / len(durations)
    median_duration = sorted_durations[len(sorted_durations) // 2]

    deviations = [
        abs(value - median_duration)
        for value in durations
    ]

    mad = median(deviations)

    print("\nDistribuzione delle durate senza recupero")
    print("-" * 65)
    print(f"Campioni: {len(durations)}")
    print(f"Minimo: {min(durations):.1f} s")
    print(f"Massimo: {max(durations):.1f} s")
    print(f"Media: {mean_duration:.2f} s")
    print(f"Mediana: {median_duration:.2f} s")
    print(f"MAD: {mad:.2f} s")

    print("\nDurate ordinate")
    print("-" * 65)

    for value in sorted_durations:
        print(f"{value:5.1f} s")

    regression = linear_regression(strokes, durations)
    slope = regression.slope
    intercept = regression.intercept

    predicted = [
        slope * count + intercept
        for count in strokes
    ]

    residuals = [
        actual - estimate
        for actual, estimate in zip(durations, predicted)
    ]

    mean_duration = sum(durations) / len(durations)

    ss_res = sum(error ** 2 for error in residuals)
    ss_tot = sum((value - mean_duration) ** 2 for value in durations)

    r_squared = 1 - ss_res / ss_tot if ss_tot else 0
    mae = sum(abs(error) for error in residuals) / len(residuals)

    print(f"\nAttività: {activity.start_time:%d/%m/%Y %H:%M}")
    print(f"Campioni utilizzati: {len(clean_data)}")
    print("\nModello di regressione")
    print("-" * 65)
    print(f"Durata stimata = {slope:.3f} * bracciate + {intercept:.3f}")
    print(f"R²: {r_squared:.3f}")
    print(f"Errore assoluto medio: {mae:.2f} s")

    print("\nConfronto tra durata reale e stimata")
    print("-" * 65)
    print(
        f"{'Vasca':>5} {'Bracc.':>7} "
        f"{'Reale':>8} {'Stimata':>8} {'Errore':>8}"
    )

    for (number, count, actual), estimate, error in zip(
        clean_data, predicted, residuals
    ):
        print(
            f"{number:5d} {count:7d} "
            f"{actual:8.1f} {estimate:8.1f} {error:+8.1f}"
        )


if __name__ == "__main__":
    main()
