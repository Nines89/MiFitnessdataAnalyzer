# application/swimming_workflow.py

from dataclasses import dataclass

from mifitness_analyzer.core.models import Activity
from mifitness_analyzer.parsers.fds_header import FDSHeader, parse_fds_header
from mifitness_analyzer.parsers.swimming_decoder import (
    SwimmingRecord,
    SwimmingSegment,
    parse_swimming_records,
    parse_swimming_segment,
)


@dataclass(frozen=True, slots=True)
class DecodedSwimmingActivity:
    """Raw FDS payload and decoded structures for a swimming activity."""

    raw_payload: bytes
    header: FDSHeader
    segment: SwimmingSegment
    records: tuple[SwimmingRecord, ...]


class SwimmingActivityWorkflow:
    """Coordinates acquisition and FDS decoding for a selected swim."""

    def __init__(self, client):
        self._client = client

    def decode(self, activity: Activity, source_activity) -> DecodedSwimmingActivity:
        detail = self._client.get_activity_detail(source_activity)
        payload = self._client.get_decrypted_sport_record(source_activity, detail)
        header = parse_fds_header(payload, data_valid_len=3)
        segment = parse_swimming_segment(header.body_data)
        records = parse_swimming_records(
            segment,
            duration_seconds=activity.duration_seconds,
        )
        return DecodedSwimmingActivity(
            raw_payload=payload,
            header=header,
            segment=segment,
            records=tuple(records),
        )
