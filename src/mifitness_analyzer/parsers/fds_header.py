from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FDSHeader:
    """Header di un payload FDS decifrato."""

    timestamp: int
    timezone_offset_minutes: int
    version: int
    sport_type: int
    reserved_byte: int
    data_valid: bytes
    body_data: bytes


def parse_fds_header(data: bytes, data_valid_len: int) -> FDSHeader:
    """Legge e valida l'header di un payload FDS."""

    if not isinstance(data, bytes):
        raise TypeError("Il payload deve essere di tipo bytes.")

    if not isinstance(data_valid_len, int) or data_valid_len < 0:
        raise ValueError("data_valid_len deve essere un intero non negativo.")

    header_len = 8 + data_valid_len

    if len(data) < header_len:
        raise ValueError(
            f"Payload troppo corto: {len(data)} byte; "
            f"header richiesto: {header_len} byte."
        )

    timestamp = int.from_bytes(data[0:4], byteorder="little")
    timezone_offset_minutes = data[4] * 15
    version = data[5]
    sport_type = data[6]
    reserved_byte = data[7]

    data_valid = data[8:header_len]
    body_data = data[header_len:]

    return FDSHeader(
        timestamp=timestamp,
        timezone_offset_minutes=timezone_offset_minutes,
        version=version,
        sport_type=sport_type,
        reserved_byte=reserved_byte,
        data_valid=data_valid,
        body_data=body_data,
    )
