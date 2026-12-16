import logging
import struct
from dataclasses import dataclass
from mifitness_analyzer.sports.swimming.models import (
    HeartRateSample, SwimLength,
    SwimmingMarker)


logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class SwimmingSegment:
    """Intestazione e dati di un segmento FDS del nuoto."""

    record_count: int
    start_timestamp: int
    records_data: bytes


@dataclass(frozen=True, slots=True)
class SwimmingRecord:
    """Record decodificato dal flusso FDS del nuoto."""

    timestamp: int
    flag: int
    style: int | None = None
    pace: int | None = None
    swolf: int | None = None
    distance_meters: int | None = None
    calories: int | None = None
    strokes: int | None = None
    stroke_rate: int | None = None
    heart_rate_data: bytes = b""
    raw_data: bytes = b""


def parse_swimming_segment(
    data: bytes
) -> SwimmingSegment:
    """Legge l'intestazione del segmento FDS one-dimensional."""

    if not isinstance(data, bytes):
        raise TypeError("Il segmento deve essere di tipo bytes.")

    if len(data) < 8:
        raise ValueError("Segmento troppo corto: servono almeno 8 byte.")

    return SwimmingSegment(
        record_count=int.from_bytes(data[0:4], "little"),
        start_timestamp=int.from_bytes(data[4:8], "little"),
        records_data=data[8:],
    )


def parse_swimming_records(
    segment: SwimmingSegment,
    duration_seconds: int,
) -> list[SwimmingRecord]:
    """Decodifica i record e conserva separatamente i blocchi HR."""

    if duration_seconds < 0:
        raise ValueError("La durata non può essere negativa.")

    data = segment.records_data
    start = segment.start_timestamp
    end = start + duration_seconds + 10

    candidates = []
    cursor = 0
    previous_timestamp = start

    for pos in range(1, len(data) - 3):
        timestamp = struct.unpack_from("<I", data, pos)[0]
        offset = pos - 1

        if not start <= timestamp <= end:
            continue

        if offset < cursor:
            continue

        flag = data[offset]

        if flag == 0:
            record_size = 36
        elif flag == 1:
            record_size = 10
            raw_data = data[offset:offset + record_size]
        else:
            continue

        if offset + record_size > len(data):
            continue

        if timestamp < previous_timestamp:
            continue

        candidates.append((offset, timestamp, flag))
        cursor = offset + record_size
        previous_timestamp = timestamp
    logger.debug("Ultimi byte del segmento FDS: %s", data[-200:].hex(" "))
    records = []

    for i, (offset, timestamp, flag) in enumerate(candidates):
        next_offset = (
            candidates[i + 1][0]
            if i + 1 < len(candidates)
            else len(data)
        )

        if flag == 0:
            hr_start = offset + 36
            hr_data = data[hr_start:next_offset]

            records.append(
                SwimmingRecord(
                    timestamp=timestamp,
                    flag=flag,
                    style=data[offset + 5],
                    pace=struct.unpack_from("<H", data, offset + 6)[0],
                    swolf=struct.unpack_from("<H", data, offset + 8)[0],
                    distance_meters=struct.unpack_from(
                        "<H", data, offset + 10
                    )[0],
                    calories=struct.unpack_from(
                        "<H", data, offset + 12
                    )[0],
                    strokes=struct.unpack_from(
                        "<H", data, offset + 14
                    )[0],
                    stroke_rate=data[offset + 18],
                    heart_rate_data=hr_data,
                )
            )
        else:
            records.append(
                SwimmingRecord(
                    timestamp=timestamp,
                    flag=flag,
                    raw_data=data[offset:offset + 10],
                )
            )
    logger.debug(
        "Candidati record FDS: attesi=%d trovati=%d",
        segment.record_count,
        len(candidates),
    )

    for index, (offset, timestamp, flag) in enumerate(candidates):
        logger.debug(
            "Record candidato %03d: offset=%d timestamp=%d flag=%d",
            index + 1,
            offset,
            timestamp,
            flag,
        )
    if len(records) != segment.record_count:
        raise ValueError(
            f"Record individuati: {len(records)}; "
            f"record dichiarati: {segment.record_count}."
        )
    for index, record in enumerate(records):
        if record.flag != 1:
            continue

        logger.debug(
            "Marker %d timestamp=%d raw=%s",
            index + 1,
            record.timestamp,
            record.raw_data.hex(" "),
        )

    return records


def reconstruct_heart_rate(
    records: list[SwimmingRecord],
    start_timestamp: int,
) -> list[HeartRateSample]:
    """Ricostruisce i campioni HR con timestamp al secondo."""

    samples = []
    first_block = True

    for record in records:
        if record.flag != 0:
            continue

        if first_block:
            block_start = start_timestamp + 1
            first_block = False
        else:
            block_start = (
                record.timestamp - len(record.heart_rate_data)
            )

        for index, bpm in enumerate(record.heart_rate_data):
            if bpm == 0:
                continue

            samples.append(
                HeartRateSample(
                    timestamp=block_start + index,
                    bpm=bpm,
                )
            )

    return samples


def reconstruct_swim_lengths(
    records: list[SwimmingRecord],
) -> list[SwimLength]:
    """Ricostruisce le vasche usando timestamp e passo registrati."""

    lengths = []

    for record in records:
        if record.flag != 0:
            continue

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

        end_time = float(record.timestamp)
        start_time = end_time - duration

        lengths.append(
            SwimLength(
                start_time=start_time,
                end_time=end_time,
                distance_meters=float(record.distance_meters),
                strokes=record.strokes,
                stroke_rate=record.stroke_rate,
                calories=record.calories,
                stroke=record.style,
                active=True,
            )
        )

    return lengths


def decode_swimming_marker(
    record: SwimmingRecord,
) -> SwimmingMarker:
    """Decodifica un record marker FDS da 10 byte."""

    if record.flag != 1:
        raise ValueError("Il record non è un marker.")

    if len(record.raw_data) != 10:
        raise ValueError(
            f"Dimensione marker non valida: {len(record.raw_data)} byte."
        )

    data = record.raw_data

    return SwimmingMarker(
        timestamp=record.timestamp,
        code=data[5],
        value_a=int.from_bytes(data[6:8], "little"),
        value_b=int.from_bytes(data[8:10], "little"),
        raw_data=data,
    )
