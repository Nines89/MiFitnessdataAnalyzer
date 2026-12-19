# analysis/swim_pause_detection.py


"""
Rilevamento automatico delle pause durante gli allenamenti di nuoto.

L'algoritmo identifica le pause analizzando la durata delle vasche in modo adattivo,
confrontando ogni vasca con quelle adiacenti per rilevare anomalie temporali relative
al ritmo del blocco corrente, invece di usare soglie assolute.
"""

from mifitness_analyzer.sports.swimming.models import SwimLength


class PauseDetectionConfig:
    """Configurazione per l'algoritmo di rilevamento pause adattivo."""

    def __init__(
        self,
        threshold_pct: float = 24.0,
        exclude_first_n: int = 1,
        exclude_last_n: int = 3,
    ):
        self.threshold_pct = threshold_pct

        self.exclude_first_n = exclude_first_n

        self.exclude_last_n = exclude_last_n


def detect_rest_periods(
    lengths: list[SwimLength],
    config: PauseDetectionConfig | None = None,
) -> list[bool]:
    """
    Identifica le pause durante l'allenamento con logica adattiva.

    Una vasca è considerata "con pausa" se la sua durata supera del `threshold_pct`%
    la durata di ALMENO UNA delle vasche adiacenti valide (precedente o successiva).

    Args:
        lengths: Lista di SwimLength (vasche attive)
        config: Configurazione dell'algoritmo (opzionale)

    Returns:
        Lista di booleani dove True indica che la vasca contiene una pausa
    """
    if config is None:
        config = PauseDetectionConfig()

    is_rest = [False] * len(lengths)
    total_vasche = len(lengths)

    for i in range(total_vasche):
        # Esclusione prime e ultime vasche (riscaldamento/defaticamento)
        if i < config.exclude_first_n:
            is_rest[i] = False
            continue
        if i >= total_vasche - config.exclude_last_n:
            is_rest[i] = False
            continue

        current_duration = lengths[i].duration_seconds

        # Determina i riferimenti validi
        # La vasca precedente è un riferimento valido solo se NON è a sua volta una pausa
        ref_prev = None
        if i > 0 and not is_rest[i-1]:
            ref_prev = lengths[i-1].duration_seconds

        # La vasca successiva è sempre un riferimento valido per il confronto
        ref_next = None
        if i + 1 < total_vasche:
            ref_next = lengths[i+1].duration_seconds

        if ref_prev is None and ref_next is None:
            continue

        is_anomalous = False

        # Confronto con la vasca precedente
        if ref_prev is not None:
            threshold_prev = ref_prev * (1 + config.threshold_pct / 100)
            if current_duration > threshold_prev:
                is_anomalous = True

        # Confronto con la vasca successiva
        if ref_next is not None:
            threshold_next = ref_next * (1 + config.threshold_pct / 100)
            if current_duration > threshold_next:
                is_anomalous = True

        is_rest[i] = is_anomalous

    return is_rest


def estimate_rest_duration(
    lengths: list[SwimLength],
    is_rest_flags: list[bool],
) -> list[float | None]:
    """
    Stima la durata della pausa per ogni vasca marcata come pausa.

    Strategia: sottrai dalla durata totale della vasca il tempo
    "normale" di nuoto, stimato come media delle vasche adiacenti non-pausa.

    Args:
        lengths: Lista di SwimLength
        is_rest_flags: Lista di booleani che indicano quali vasche hanno pausa

    Returns:
        Lista di durate stimate delle pause (None se non è una pausa o se
        non ci sono riferimenti validi)
    """
    if len(lengths) != len(is_rest_flags):
        raise ValueError(
            f"Lunghezze diverse: {len(lengths)} lunghezze, "
            f"{len(is_rest_flags)} flag"
        )

    rest_durations = []

    for i, (length, is_rest) in enumerate(zip(lengths, is_rest_flags)):
        if not is_rest:
            rest_durations.append(None)
            continue

        # Raccogli durate delle vasche adiacenti non-pausa
        adjacent_durations = []

        # Precedente (se non è pausa)
        if i > 0 and not is_rest_flags[i - 1]:
            adjacent_durations.append(lengths[i - 1].duration_seconds)

        # Successiva (se non è pausa)
        if i + 1 < len(lengths) and not is_rest_flags[i + 1]:
            adjacent_durations.append(lengths[i + 1].duration_seconds)

        if not adjacent_durations:
            rest_durations.append(None)
            continue

        # Tempo normale di nuoto = media delle vasche adiacenti
        normal_swim_time = sum(adjacent_durations) / len(adjacent_durations)

        # Durata pausa = durata totale - tempo normale
        rest_duration = length.duration_seconds - normal_swim_time

        # Assicurati che sia non negativa
        rest_durations.append(max(0.0, rest_duration))

    return rest_durations


def split_lengths_with_pauses(
    lengths: list[SwimLength],
    is_rest_flags: list[bool],
    rest_durations: list[float | None],
) -> list[SwimLength]:
    """
    Divide le vasche lunghe in due parti: nuoto attivo e pausa.

    Per ogni vasca marcata come pausa, crea due SwimLength:
    1. La parte attiva (nuoto vero)
    2. La parte di pausa (active=False)

    Args:
        lengths: Lista originale di SwimLength
        is_rest_flags: Flag delle pause
        rest_durations: Durate stimate delle pause

    Returns:
        Lista espansa di SwimLength con pause separate
    """
    if len(lengths) != len(is_rest_flags) or len(lengths) != len(rest_durations):
        raise ValueError("Le liste devono avere la stessa lunghezza")

    result = []

    for i, (length, is_rest, rest_dur) in enumerate(zip(lengths, is_rest_flags, rest_durations)):
        if not is_rest or rest_dur is None:
            # Nessuna pausa, mantieni la vasca così com'è
            result.append(length)
        else:
            # Dividi in nuoto attivo + pausa
            active_duration = length.duration_seconds - rest_dur

            # Vasca attiva
            active_length = SwimLength(
                start_time=length.start_time,
                end_time=length.start_time + active_duration,
                distance_meters=length.distance_meters,
                strokes=length.strokes,
                stroke_rate=length.stroke_rate,
                calories=length.calories,
                stroke=length.stroke,
                active=True,
            )

            # Pausa
            pause_length = SwimLength(
                start_time=active_length.end_time,
                end_time=length.end_time,
                distance_meters=0.0,
                strokes=None,
                stroke_rate=None,
                calories=None,
                stroke=None,
                active=False,
            )

            result.append(active_length)
            result.append(pause_length)

    return result