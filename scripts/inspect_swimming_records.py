from getpass import getpass
from statistics import median

from mifitness_analyzer.application.activity_catalog import ActivityCatalog
from mifitness_analyzer.application.swimming_workflow import SwimmingActivityWorkflow
from mifitness_analyzer.core.date_utils import parse_date
from mifitness_analyzer.services.mi_fitness_client import MiFitnessClient
from mifitness_analyzer.parsers.swimming_decoder import reconstruct_heart_rate
from mifitness_analyzer.analysis.swim_pause_detection import (
    LengthObservation,
    PauseDetectionConfig,
    detect_rest_periods,
    evaluate_detection, estimate_rest_duration,
)

RESTS_AFTER = {
    "10/12/2026": {
       8, 10, 12, 14, 16, 20, 24, 28, 32, 36, 40
    },
    "13/12/2026": set(),
    "18/12/2026": {
        8, 10, 12, 14, 16, 20, 24, 28, 32, 36, 40
    },
}


def load_session(date_text, catalog, workflow):
    target_date = parse_date(date_text)
    activities = catalog.for_date(target_date)

    swimming_activities = [
        activity for activity in activities
        if (activity.sport or "").strip().casefold()
           in {"swim", "swimming", "pool_swimming"}
    ]

    if len(swimming_activities) != 1:
        raise RuntimeError(
            f"{date_text}: attesa una sola attività di nuoto, "
            f"trovate {len(swimming_activities)}"
        )

    activity = swimming_activities[0]
    source_activity = catalog.source_for(activity.activity_id)
    decoded = workflow.decode(activity, source_activity)

    heart_rate_samples = reconstruct_heart_rate(
        list(decoded.records),
        start_timestamp=decoded.segment.start_timestamp,
    )

    records = [
        record for record in decoded.records
        if record.flag == 0
    ]

    rest_after = RESTS_AFTER[date_text]

    if any(number > len(records) for number in rest_after):
        raise RuntimeError(
            f"{date_text}: una posizione di recupero supera "
            f"il numero di vasche ({len(records)})"
        )

    observations = []
    previous_timestamp = None

    for number, record in enumerate(records, start=1):
        timestamp_delta = None

        if previous_timestamp is not None:
            timestamp_delta = record.timestamp - previous_timestamp

        previous_timestamp = record.timestamp

        if (
                record.pace is None
                or record.distance_meters is None
                or record.distance_meters <= 0
                or record.pace <= 0
        ):
            continue

        duration = (
            record.pace * record.distance_meters / 100
        )

        stroke_rate = (
            record.strokes / duration
            if record.strokes and duration > 0
            else None
        )

        # Calcola HR media per questa vasca
        hr_avg = None
        if heart_rate_samples and record.timestamp:
            vasca_start = record.timestamp - duration
            vasca_end = record.timestamp

            hr_in_vasca = [
                sample.bpm
                for sample in heart_rate_samples
                if vasca_start <= sample.timestamp <= vasca_end
            ]

            if hr_in_vasca:
                hr_avg = sum(hr_in_vasca) / len(hr_in_vasca)

        observations.append(
            LengthObservation(
                date=date_text,
                number=number,
                duration=duration,
                strokes=record.strokes,
                stroke_rate=stroke_rate,
                hr_avg=hr_avg,
                timestamp_delta=timestamp_delta,
                has_rest_after=number in rest_after,
            )
        )

    return activity, observations


def print_detection_results(title, observations, predicted_flags):
    print(f"\n{title}")
    print("-" * 105)

    # Matrice di confusione
    metrics = evaluate_detection(observations, predicted_flags)

    print(f"{'VP':>5} {'FP':>5} {'FN':>5} {'VN':>5} {'Accuratezza':>12}")
    print(
        f"{metrics['tp']:5d} {metrics['fp']:5d} "
        f"{metrics['fn']:5d} {metrics['tn']:5d} "
        f"{metrics['accuracy'] * 100:11.1f}%"
    )

    # Stima durate delle pause
    rest_durations = estimate_rest_duration(observations, predicted_flags)

    # Dettaglio vasche rilevate
    print("\nDettaglio rilevamento:")
    print(
        f"{'Vasca':>5} {'Durata':>7} {'Predetto':>9} "
        f"{'Reale':>9} {'Match':>6} {'Durata Pausa':>13}"
    )

    for obs, predicted, rest_dur in zip(observations, predicted_flags, rest_durations):
        actual = obs.has_rest_after
        match = "✓" if predicted == actual else "✗"
        pred_label = "SÌ" if predicted else "NO"
        real_label = "SÌ" if actual else "NO"

        if rest_dur is not None:
            rest_label = f"{rest_dur:.1f}s"
        else:
            rest_label = "-"

        print(
            f"{obs.number:5d} {obs.duration:7.1f} "
            f"{pred_label:>9} {real_label:>9} {match:>6} "
            f"{rest_label:>13}"
        )

    # Riepilogo pause
    valid_rests = [d for d in rest_durations if d is not None]
    if valid_rests:
        print(f"\nRiepilogo pause rilevate:")
        print(f"  Numero pause: {len(valid_rests)}")
        print(f"  Durata media: {sum(valid_rests) / len(valid_rests):.1f}s")
        print(f"  Durata minima: {min(valid_rests):.1f}s")
        print(f"  Durata massima: {max(valid_rests):.1f}s")
        print(f"  Durata totale: {sum(valid_rests):.1f}s")


def main():
    client = MiFitnessClient(password_provider=getpass)
    catalog = ActivityCatalog(client)
    workflow = SwimmingActivityWorkflow(client)

    # Configurazione adattiva:
    # 20% di tolleranza, esclude 1 vasca iniziale e 3 finali
    config = PauseDetectionConfig(
        threshold_pct=24.0,
        exclude_first_n=1,
        exclude_last_n=3,
    )

    all_observations = []
    all_predicted = []

    for date_text in RESTS_AFTER:
        activity, observations = load_session(
            date_text, catalog, workflow
        )

        # Rileva pause con logica adattiva
        predicted_flags = detect_rest_periods(observations, config)

        # Mostra risultati per sessione
        date_formatted = activity.start_time.strftime("%d/%m/%Y")
        print_detection_results(
            f"RILEVAMENTO PAUSE ADATTIVO - {date_formatted}",
            observations,
            predicted_flags,
        )

        all_observations.extend(observations)
        all_predicted.extend(predicted_flags)

    # Risultato complessivo
    print_detection_results(
        "RILEVAMENTO PAUSE ADATTIVO - TUTTI GLI ALLENAMENTI",
        all_observations,
        all_predicted,
    )


if __name__ == "__main__":
    main()