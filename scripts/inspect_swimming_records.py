
from dataclasses import dataclass
from getpass import getpass
from statistics import median

from mifitness_analyzer.application.activity_catalog import ActivityCatalog
from mifitness_analyzer.application.swimming_workflow import SwimmingActivityWorkflow
from mifitness_analyzer.core.date_utils import parse_date
from mifitness_analyzer.services.mi_fitness_client import MiFitnessClient

from mifitness_analyzer.parsers.swimming_decoder import (
    reconstruct_heart_rate,
)

# Etichette di riferimento: recuperi effettuati DOPO queste vasche.
RESTS_AFTER = {
    "10/12/2026": {
        8, 10, 12, 14, 16, 20, 24, 28, 32, 36, 40
    },
    "13/12/2026": set(),
    "16/12/2026": {
        8, 10, 12, 14, 16, 20, 24, 28, 32, 36
    },
}

THRESHOLDS = [30, 32, 34, 35, 36, 38, 40, 45]


@dataclass(frozen=True, slots=True)
class LengthObservation:
    date: str
    number: int
    duration: float
    strokes: int | None
    stroke_rate: float | None
    hr_avg: float | None
    timestamp_delta: float | None
    has_rest_after: bool


def load_session(date_text, catalog, workflow):
    target_date = parse_date(date_text)
    activities = catalog.for_date(target_date)

    swimming_activities = [
        activity for activity in activities
        if (activity.sport or "").strip().casefold()
        in {"swim", "swimming"}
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

    print(f"\nFREQUENZA CARDIACA - {date_text}")
    print("-" * 65)

    if heart_rate_samples:
        offsets = [
            sample.timestamp - decoded.segment.start_timestamp
            for sample in heart_rate_samples
        ]

        bpm_values = [
            sample.bpm
            for sample in heart_rate_samples
        ]

        print(f"Campioni validi: {len(heart_rate_samples)}")
        print(
            f"Primo campione: +{min(offsets)} s"
        )
        print(
            f"Ultimo campione: +{max(offsets)} s"
        )
        print(f"HR minima: {min(bpm_values)} bpm")
        print(f"HR massima: {max(bpm_values)} bpm")
        print(
            f"HR media: "
            f"{sum(bpm_values) / len(bpm_values):.1f} bpm"
        )
    else:
        print("Nessun campione HR disponibile")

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


def confusion_matrix(observations, threshold):
    tp = fp = fn = tn = 0

    for item in observations:
        predicted = item.duration > threshold
        actual = item.has_rest_after

        if actual and predicted:
            tp += 1
        elif not actual and predicted:
            fp += 1
        elif actual and not predicted:
            fn += 1
        else:
            tn += 1

    return tp, fp, fn, tn


def print_thresholds(title, observations):
    print(f"\n{title}")
    print("-" * 75)

    print(
        f"{'Soglia':>9} {'VP':>5} {'FP':>5} "
        f"{'FN':>5} {'VN':>5}"
    )

    for threshold in THRESHOLDS:
        tp, fp, fn, tn = confusion_matrix(
            observations, threshold
        )

        print(
            f">{threshold:2d} s"
            f"{tp:6d}{fp:6d}{fn:6d}{tn:6d}"
        )


def print_distribution(title, observations):
    durations = [item.duration for item in observations]

    print(f"\n{title}")
    print("-" * 65)

    if not durations:
        print("Nessun campione")
        return

    center = median(durations)
    mad = median([
        abs(value - center)
        for value in durations
    ])

    print(f"Campioni: {len(durations)}")
    print(f"Minimo: {min(durations):.1f} s")
    print(f"Massimo: {max(durations):.1f} s")
    print(f"Media: {sum(durations) / len(durations):.2f} s")
    print(f"Mediana: {center:.2f} s")
    print(f"MAD: {mad:.2f} s")


def print_anomaly_neighborhoods(observations):
    by_position = {
        (item.date, item.number): item
        for item in observations
    }

    anomalies = sorted(
        (
            item for item in observations
            if item.duration > 35
        ),
        key=lambda item: (item.date, item.number),
    )

    print("\nFinestre delle vasche oltre 35 secondi")
    print("-" * 145)
    print(
        f"{'Data':>10} {'Vasca':>5} "
        f"{'Durata':>7} {'Strokes':>8} {'SR':>6} "
        f"{'HR avg':>7} {'-2':>7} {'-1':>7} {'TARGET':>9} "
        f"{'+1':>7} {'+2':>7} {'Recupero':>10}"
    )

    def format_duration(date, number):
        item = by_position.get((date, number))

        if item is None:
            return "-"

        return f"{item.duration:.1f}"

    for item in anomalies:
        date = item.date
        number = item.number

        previous_2 = format_duration(date, number - 2)
        previous_1 = format_duration(date, number - 1)
        following_1 = format_duration(date, number + 1)
        following_2 = format_duration(date, number + 2)

        duration = f"{item.duration:.1f}"
        strokes = str(item.strokes) if item.strokes else "-"
        stroke_rate = f"{item.stroke_rate:.2f}" if item.stroke_rate else "-"
        hr_avg = f"{item.hr_avg:.0f}" if item.hr_avg else "-"
        rest_label = "SÌ" if item.has_rest_after else "NO"

        print(
            f"{date:>10} {number:5d} "
            f"{duration:>7} {strokes:>8} {stroke_rate:>6} "
            f"{hr_avg:>7} {previous_2:>7} {previous_1:>7} "
            f"{duration:>9} {following_1:>7} "
            f"{following_2:>7} {rest_label:>10}"
        )


def print_timestamp_comparison(observations):
    differences = [
        abs(item.duration - item.timestamp_delta)
        for item in observations
        if item.timestamp_delta is not None
    ]

    print("\nConfronto durata e delta timestamp")
    print("-" * 65)

    if not differences:
        print("Campioni insufficienti")
        return

    print(f"Campioni: {len(differences)}")
    print(f"Scarto mediano: {median(differences):.2f} s")
    print(f"Scarto massimo: {max(differences):.2f} s")


def main():
    client = MiFitnessClient(password_provider=getpass)
    catalog = ActivityCatalog(client)
    workflow = SwimmingActivityWorkflow(client)

    sessions = []
    all_observations = []

    for date_text in RESTS_AFTER:
        activity, observations = load_session(
            date_text, catalog, workflow
        )

        sessions.append((activity, observations))
        all_observations.extend(observations)

        print(
            f"\nAttività: {activity.start_time:%d/%m/%Y %H:%M}"
            f" | Vasche: {len(observations)}"
            f" | Recuperi: "
            f"{sum(item.has_rest_after for item in observations)}"
        )

    # Risultati separati per allenamento.
    for activity, observations in sessions:
        date_text = activity.start_time.strftime("%d/%m/%Y")

        print_thresholds(
            f"SOGLIE - {date_text}",
            observations,
        )

        print_distribution(
            f"VASCHE SENZA RECUPERO - {date_text}",
            [
                item for item in observations
                if not item.has_rest_after
            ],
        )

        print_distribution(
            f"VASCHE CON RECUPERO - {date_text}",
            [
                item for item in observations
                if item.has_rest_after
            ],
        )

        print_timestamp_comparison(observations)

    # Risultato complessivo.
    print_thresholds(
        "SOGLIE - TUTTI GLI ALLENAMENTI",
        all_observations,
    )

    print_distribution(
        "TUTTE LE VASCHE SENZA RECUPERO",
        [
            item for item in all_observations
            if not item.has_rest_after
        ],
    )

    print_distribution(
        "TUTTE LE VASCHE CON RECUPERO",
        [
            item for item in all_observations
            if item.has_rest_after
        ],
    )

    print_anomaly_neighborhoods(all_observations)


if __name__ == "__main__":
    main()
