from contextlib import redirect_stdout
from io import StringIO

from mifitness_analyzer.parsers.swimming_decoder import (
    decode_swimming_marker,
    reconstruct_heart_rate,
    reconstruct_swim_lengths,
)


def render_swimming_report(header, segment, records) -> str:
    """Build the human-readable swimming analysis report."""
    output = StringIO()
    with redirect_stdout(output):
        _write_swimming_report(header, segment, records)
    return output.getvalue()


def _write_swimming_report(header, segment, records) -> None:
    print(f"Timestamp: {header.timestamp}")
    print(f"Timezone offset: {header.timezone_offset_minutes} minuti")
    print(f"Versione FDS: {header.version}")
    print(f"Sport type: {header.sport_type}")
    print(f"Data valid: {header.data_valid.hex(' ')}")
    print(f"Dimensione body: {len(header.body_data)} byte")
    print(f"Record dichiarati: {segment.record_count}")
    print(f"Timestamp segmento: {segment.start_timestamp}")
    print(f"Dimensione record data: {len(segment.records_data)} byte")

    print("\nVALORI DISTINTI DEI RECORD FDS:")

    for field in (
            "style",
            "pace",
            "swolf",
            "distance_meters",
            "stroke_rate",
    ):
        values = sorted(
            {
                getattr(record, field)
                for record in records
                if record.flag == 0
                   and getattr(record, field) is not None
            }
        )

        print(f"{field}: {values}")
        print("#########################################################")

    from collections import Counter

    style_counts = Counter(
        record.style
            for record in records
            if record.flag == 0
    )

    print("\nDISTRIBUZIONE STILI:")
    for style, count in sorted(style_counts.items()):
        print(f"Style {style}: {count} vasche")
    print("#########################################################")

    print(f"Record decodificati: {len(records)}")
    print(f"Vasche (flag 0): {sum(r.flag == 0 for r in records)}")
    print(f"Marker (flag 1): {sum(r.flag == 1 for r in records)}")

    print("\nRICOSTRUZIONE FREQUENZA CARDIACA...")

    heart_rate_samples = reconstruct_heart_rate(
        records,
        start_timestamp=header.timestamp,
    )

    timestamps = [sample.timestamp for sample in heart_rate_samples]

    gaps = [
        timestamps[i] - timestamps[i - 1] - 1
        for i in range(1, len(timestamps))
        if timestamps[i] - timestamps[i - 1] > 1
    ]

    if heart_rate_samples:
        bpm_values = [sample.bpm for sample in heart_rate_samples]

        print(f"Campioni HR validi: {len(heart_rate_samples)}")
        print(f"HR minima: {min(bpm_values)} bpm")
        print(f"HR massima: {max(bpm_values)} bpm")
        print(f"HR media: {sum(bpm_values) / len(bpm_values):.1f} bpm")
        print(f"Primo campione: +{timestamps[0] - header.timestamp} secondi")
        print(f"Ultimo campione: +{timestamps[-1] - header.timestamp} secondi")
        print(f"Interruzioni: {len(gaps)}")
        print(f"Secondi mancanti: {sum(gaps)}")
    else:
        print("Nessun campione HR disponibile.")

    print("\nRICOSTRUZIONE VASCHE...")

    swim_lengths = reconstruct_swim_lengths(records)

    print(f"Vasche ricostruite: {len(swim_lengths)}")
    print(
        f"Distanza totale: "
        f"{sum(length.distance_meters for length in swim_lengths):.0f} m"
    )

    if swim_lengths:
        total_duration = sum(
            length.duration_seconds for length in swim_lengths
        )

        print(f"Tempo totale stimato di nuotata: {total_duration:.1f} s")
        print("\nPRIME 5 VASCHE:")

        for index, length in enumerate(swim_lengths[:5], start=1):
            print(
                f"{index:02d} | "
                f"inizio=+{length.start_time - header.timestamp:.2f}s | "
                f"fine=+{length.end_time - header.timestamp:.2f}s | "
                f"durata={length.duration_seconds:.2f}s | "
                f"distanza={length.distance_meters:.0f}m"
            )

    #region ANALISI TEMPORALE MARKER FDS
    print("\nANALISI TEMPORALE MARKER FDS...")

    for record in records:
        if record.flag != 1:
            continue

        previous_lengths = [
            length for length in swim_lengths
            if length.end_time <= record.timestamp
        ]

        next_lengths = [
            length for length in swim_lengths
            if length.end_time > record.timestamp
        ]

        previous_length = (
            previous_lengths[-1] if previous_lengths else None
        )

        next_length = (
            next_lengths[0] if next_lengths else None
        )

        marker_elapsed = record.timestamp - header.timestamp

        previous_end = (
            previous_length.end_time - header.timestamp
            if previous_length else None
        )

        next_start = (
            next_length.start_time - header.timestamp
            if next_length else None
        )

        pause_estimate = (
            next_start - marker_elapsed
            if next_start is not None else None
        )

        print(
            f"Marker +{marker_elapsed:4d}s | "
            f"fine precedente +{previous_end if previous_end is not None else '-'}s | "
            f"inizio successiva +{next_start if next_start is not None else '-'}s | "
            f"intervallo stimato={pause_estimate if pause_estimate is not None else '-'}s"
        )
    #endregion
    length_records = [
        record for record in records
        if record.flag == 0
    ]

    marker_records = [
        record for record in records
        if record.flag == 1
    ]
    #region ULTIMO GRUPPO DI 100 METRI
    print("\nVERIFICA CAMPI MARKER SU TUTTI I GRUPPI:")

    for index, marker in enumerate(marker_records):
        group = length_records[index * 4:(index + 1) * 4]

        if len(group) != 4:
            continue

        decoded_marker = decode_swimming_marker(marker)

        marker_a = decoded_marker.value_a
        marker_b = decoded_marker.value_b

        pace_values = [record.pace for record in group]
        swolf_values = [record.swolf for record in group]

        pace_average = sum(pace_values) / 4
        swolf_sum = sum(swolf_values)

        print(
            f"100m {index + 1:02d} | "
            f"A={marker_a} / pace medio={pace_average:.2f} | "
            f"B={marker_b} / SWOLF somma={swolf_sum}"
        )
    #endregion
    #region MARKER E GRUPPI DI 4 VASCHE
    print("\nCORRELAZIONE MARKER E GRUPPI DI 4 VASCHE:")

    for index, marker in enumerate(marker_records):
        group = length_records[index * 4:(index + 1) * 4]

        styles = [record.style for record in group]

        print(
            f"Gruppo {index + 1:02d} | "
            f"stili={styles} | "
            f"codice marker={decode_swimming_marker(marker).code}"
        )
    #endregion
    # region ANALISI GRUPPI DA 100 METRI
    print("\nANALISI GRUPPI DA 100 METRI:")

    previous_timestamp = header.timestamp

    for index, marker in enumerate(marker_records):
        group = length_records[index * 4:(index + 1) * 4]

        if len(group) != 4:
            continue

        interval = marker.timestamp - previous_timestamp

        avg_pace = sum(r.pace for r in group) / 4
        avg_swolf = sum(r.swolf for r in group) / 4
        avg_stroke_rate = sum(r.stroke_rate for r in group) / 4

        estimated_duration = sum(
            r.pace * r.distance_meters / 100
                for r in group
        )

        print(
            f"100m {index + 1:02d} | "
            f"marker={decode_swimming_marker(marker)} | "
            f"intervallo={interval}s | "
            f"durata stimata={estimated_duration:.1f}s | "
            f"pace medio={avg_pace:.1f} | "
            f"SWOLF medio={avg_swolf:.1f} | "
            f"frequenza media={avg_stroke_rate:.1f}"
        )

        previous_timestamp = marker.timestamp
    #endregion
    #region STATISTICHE AGGREGATE VASCHE
    print("\nSTATISTICHE AGGREGATE VASCHE:")

    active_records = [
        record for record in records
        if record.flag == 0
    ]

    for field in ("pace", "swolf", "stroke_rate", "strokes", "calories"):
        values = [
            getattr(record, field)
            for record in active_records
            if getattr(record, field) is not None
        ]

        if values:
            print(
                f"{field}: "
                f"min={min(values)}, "
                f"max={max(values)}, "
                f"media={sum(values) / len(values):.2f}, "
                f"somma={sum(values)}"
            )
    #endregion

