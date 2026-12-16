from mifitness_analyzer.sports.swimming.models import (
    SwimLength,
    SwimLap,
)


SWIM_END_TIME = "1"
SWIM_STYLE = "11"
SWIM_STROKE_COUNT = "16"
SWIM_STROKE_FREQ = "17"


def fit_swim_stroke(mi_style: object) -> int | None:
    """Converte lo stile Mi Fitness nel relativo codice FIT."""

    if isinstance(mi_style, bool) or not isinstance(mi_style, int):
        return None

    return mi_style if mi_style in range(5) else None


class SwimmingParser:
    """Ricostruisce vasche, serie attive e pause dal dettaglio Mi Fitness."""

    def parse(self, detail) -> list[SwimLap]:
        active_sets = self._active_sets(detail)
        laps = []
        cursor = detail.start_time

        for lengths in active_sets:
            if lengths[0].start_time > cursor:
                laps.append(self._rest_lap(cursor, lengths[0].start_time))

            laps.append(self._active_set_lap(lengths))
            cursor = lengths[-1].end_time

        session_end = detail.start_time + detail.total_duration_seconds

        if laps and cursor < session_end:
            laps.append(self._rest_lap(cursor, session_end))

        return laps

    def _active_sets(self, detail) -> list[list[SwimLength]]:
        """Raggruppa le vasche attive separate dai marker di pausa."""

        sets = []
        current = []
        previous_end = detail.start_time

        for sample in detail.samples:
            extras = sample.raw_sample.get("extras")

            if not isinstance(extras, dict):
                continue

            end_time = extras.get(SWIM_END_TIME)

            if not isinstance(end_time, int) or isinstance(end_time, bool):
                continue

            if not sample.distance_meters:
                if current:
                    sets.append(current)
                    current = []
                continue

            start_time = previous_end
            pace = sample.raw_sample.get("pace")

            if isinstance(pace, int) and not isinstance(pace, bool) and pace > 0:
                start_time = max(
                    previous_end,
                    end_time - round(
                        pace * sample.distance_meters / 100
                    ),
                )

            if end_time <= start_time:
                continue

            current.append(
                SwimLength(
                    start_time=start_time,
                    end_time=end_time,
                    distance_meters=sample.distance_meters,
                    strokes=extras.get(SWIM_STROKE_COUNT),
                    stroke_rate=extras.get(SWIM_STROKE_FREQ),
                    calories=sample.calories,
                    stroke=fit_swim_stroke(extras.get(SWIM_STYLE)),
                )
            )

            previous_end = end_time

        if current:
            sets.append(current)

        return sets

    def _active_set_lap(self, lengths: list[SwimLength]) -> SwimLap:
        """Inserisce le pause interne a una serie."""

        tiled = []
        previous_end = lengths[0].start_time

        for length in lengths:
            if length.start_time > previous_end:
                tiled.append(self._rest_length(previous_end, length.start_time))

            tiled.append(length)
            previous_end = length.end_time

        return SwimLap(lengths=tuple(tiled))

    def _rest_lap(self, start_time: int, end_time: int) -> SwimLap:
        return SwimLap(
            lengths=(self._rest_length(start_time, end_time),)
        )

    @staticmethod
    def _rest_length(start_time: int, end_time: int) -> SwimLength:
        return SwimLength(
            start_time=start_time,
            end_time=end_time,
            distance_meters=0.0,
            strokes=None,
            stroke_rate=None,
            calories=None,
            active=False,
        )
