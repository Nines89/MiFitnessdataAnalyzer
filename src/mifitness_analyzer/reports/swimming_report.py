# reports/swimming_report.py

from datetime import datetime, timedelta, timezone

from mifitness_analyzer.parsers.swimming_decoder import (
    reconstruct_heart_rate,
    reconstruct_swim_lengths,
)
from mifitness_analyzer.analysis.swimming_analysis import (
    calculate_intervals,
)
from mifitness_analyzer.analysis.swim_pause_detection import (
    detect_rest_periods,
    estimate_rest_duration,
)


def _format_duration(seconds: float) -> str:
    """Formatta una durata in HH:MM:SS oppure MM:SS."""

    total_seconds = round(seconds)
    minutes, seconds = divmod(total_seconds, 60)
    hours, minutes = divmod(minutes, 60)

    if hours:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    return f"{minutes:02d}:{seconds:02d}"


def _format_pace(duration_seconds: float, distance_meters: float) -> str:
    """Calcola il passo medio in formato MM:SS/100m."""

    if distance_meters <= 0:
        return "-"

    pace_seconds = duration_seconds / distance_meters * 100

    return f"{_format_duration(pace_seconds)}/100m"



def render_swimming_report(
    header,
    segment,
    records,
    duration_seconds: int,
) -> str:
    """Genera un report tecnico leggibile dell'allenamento di nuoto."""

    lines = []

    # Ricostruzione dati
    heart_rate_samples = reconstruct_heart_rate(
        records,
        start_timestamp=header.timestamp,
    )

    swim_lengths = reconstruct_swim_lengths(records)

    swim_lengths = sorted(
        (length for length in swim_lengths if length.active),
        key=lambda length: (length.start_time, length.end_time),
    )

    is_rest_flags = detect_rest_periods(swim_lengths)

    rest_durations = estimate_rest_duration(
        swim_lengths,
        is_rest_flags,
    )

    intervals = calculate_intervals(swim_lengths)

    # Statistiche generali
    total_distance = sum(
        length.distance_meters for length in swim_lengths
    )

    swimming_duration = sum(
        length.duration_seconds for length in swim_lengths
    )

    interval_duration = sum(
        max(0, interval.duration_seconds)
        for interval in intervals
    )

    overlap_count = sum(
        interval.overlaps for interval in intervals
    )

    rest_count = sum(is_rest_flags)

    rest_lengths = [
        index + 1
        for index, is_rest in enumerate(is_rest_flags)
        if is_rest
    ]

    estimated_rest_durations = [
        duration
        for duration in rest_durations
        if duration is not None
    ]

    total_estimated_rest = sum(estimated_rest_durations)
    average_estimated_rest = (
        total_estimated_rest / len(estimated_rest_durations)
        if estimated_rest_durations
        else None
    )

    start_datetime = datetime.fromtimestamp(
        header.timestamp,
        tz=timezone(
            timedelta(minutes=header.timezone_offset_minutes)
        ),
    )


    # Intestazione
    lines.append("ALLENAMENTO NUOTO")
    lines.append("=" * 65)
    lines.append(
        f"Data: {start_datetime.strftime('%d/%m/%Y')}"
    )
    lines.append(
        f"Ora: {start_datetime.strftime('%H:%M')}"
    )

    # Riepilogo
    lines.append("")
    lines.append("RIEPILOGO")
    lines.append("-" * 65)

    lines.append(f"Distanza: {total_distance:.0f} m")
    lines.append(
        f"Durata: {_format_duration(duration_seconds)}"
    )
    lines.append(f"Vasche: {len(swim_lengths)}")
    lines.append(
        f"Passo medio: "
        f"{_format_pace(duration_seconds, total_distance)}"
    )

    # Frequenza cardiaca
    lines.append("")
    lines.append("FREQUENZA CARDIACA")
    lines.append("-" * 65)

    if heart_rate_samples:
        bpm_values = [
            sample.bpm for sample in heart_rate_samples
        ]

        lines.append(
            f"Media: {sum(bpm_values) / len(bpm_values):.0f} bpm"
        )
        lines.append(f"Minima: {min(bpm_values)} bpm")
        lines.append(f"Massima: {max(bpm_values)} bpm")
    else:
        lines.append("Nessun campione HR disponibile.")


    # Efficienza
    lines.append("")
    lines.append("EFFICIENZA")
    lines.append("-" * 65)

    if swim_lengths:
        strokes = [
            length.strokes
            for length in swim_lengths
            if length.strokes is not None
        ]

        swolf_values = [
            length.swolf
            for length, is_rest in zip(swim_lengths, is_rest_flags)
            if length.swolf is not None and not is_rest
        ]

        if strokes:
            lines.append(
                f"Bracciate totali: {sum(strokes)}"
            )
            lines.append(
                f"Media per vasca: {sum(strokes) / len(strokes):.1f}"
            )

        if swolf_values:
            lines.append(
                f"SWOLF - min: {min(swolf_values)} | "
                f"media: {sum(swolf_values) / len(swolf_values):.1f} | "
                f"max: {max(swolf_values)}"
            )

    else:
        lines.append("Nessuna vasca disponibile.")


    # Dettaglio allenamento
    lines.append("")
    lines.append("DETTAGLIO ALLENAMENTO")
    lines.append("-" * 75)

    if not swim_lengths:
        lines.append("Nessuna vasca ricostruita.")
    else:
        lines.append(
            f"{'#':>3} | {'Tipo':<18} | {'Tempo':>7} | "
            f"{'Passo/100m':>11} | {'Br.':>5} | {'SWOLF':>5}"
        )

        lines.append("-" * 75)


        for index, (length, is_rest, rest_duration) in enumerate(
            zip(swim_lengths, is_rest_flags, rest_durations),
            start=1,
        ):
            swim_duration = length.duration_seconds

            if is_rest and rest_duration is not None:
                swim_duration = max(
                    0.0,
                    swim_duration - rest_duration,
                )

            pace = _format_pace(
                swim_duration,
                length.distance_meters,
            )

            strokes = (
                str(length.strokes)
                if length.strokes is not None
                else "—"
            )

            swolf = (
                str(length.swolf)
                if length.swolf is not None
                else "—"
            )

            lines.append(
                f"{index:>3} | "
                f"{'NUOTO':<18} | "
                f"{_format_duration(swim_duration):>7} | "
                f"{pace:>11} | "
                f"{strokes:>5} | "
                f"{swolf:>5}"
            )

            if is_rest:
                rest_time = (
                    _format_duration(rest_duration)
                    if rest_duration is not None
                    else "—"
                )

                lines.append(
                    f"{'':>3} | "
                    f"{'RECUPERO STIMATO':<18} | "
                    f"{rest_time:>7} | "
                    f"{'—':>11} | "
                    f"{'—':>5} | "
                    f"{'—':>5}"
                )

    return "\n".join(lines)
