"""
Rilevamento automatico delle pause durante gli allenamenti di nuoto.

L'algoritmo identifica le pause analizzando la durata delle vasche e il contesto
temporale, distinguendo tra:
- Pause effettive (recuperi tra serie)
- Riscaldamento (prima vasca)
- Defaticamento (ultime vasche)
- Serie specifiche (vasche lunghe consecutive)
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LengthObservation:
    """Osservazione di una singola vasca."""

    date: str
    number: int
    duration: float
    strokes: int | None
    stroke_rate: float | None
    hr_avg: float | None
    timestamp_delta: float | None
    has_rest_after: bool


@dataclass(frozen=True, slots=True)
class PauseDetectionConfig:
    """Configurazione ottimizzata per l'algoritmo di rilevamento pause."""

    # Soglia durata per considerare una vasca come potenziale recupero
    # Abbassata a 33s per catturare recuperi brevi (32-34s)
    rest_threshold: float = 33.0

    # Soglia per considerare una vasca "normale" (senza recupero)
    normal_threshold: float = 32.0

    # Escludere le prime N vasche (riscaldamento)
    exclude_first_n: int = 1

    # Escludere le ultime N vasche (defaticamento)
    # Impostato a 3 per evitare falsi positivi nelle vasche finali
    exclude_last_n: int = 3


def detect_rest_periods(
    observations: list[LengthObservation],
    config: PauseDetectionConfig | None = None,
) -> list[bool]:
    """
    Identifica le pause durante l'allenamento.

    Args:
        observations: Lista di osservazioni delle vasche
        config: Configurazione dell'algoritmo (opzionale)

    Returns:
        Lista di booleani dove True indica che la vasca è seguita da una pausa

    Strategia:
    1. Vasca > rest_threshold → potenziale recupero
    2. Se è tra le prime N vasche → riscaldamento (non recupero)
    3. Se è tra le ultime N vasche → defaticamento (non recupero)
    4. Se è seguita da vasca normale (< normal_threshold) → recupero confermato
    5. Se è seguita da altra vasca lunga → serie specifica (non recupero)
    """
    if config is None:
        config = PauseDetectionConfig()

    rest_flags = []
    total_vasche = len(observations)

    for i, obs in enumerate(observations):
        is_rest = False

        # Regola 1: durata > soglia (33s invece di 35s)
        if obs.duration > config.rest_threshold:
            # Regola 2: esclusione prime vasche (riscaldamento)
            if obs.number <= config.exclude_first_n:
                is_rest = False
            # Regola 3: esclusione ultime vasche (defaticamento)
            elif obs.number > total_vasche - config.exclude_last_n:
                is_rest = False
            else:
                # Regola 4: contesto temporale
                next_obs = observations[i + 1] if i + 1 < total_vasche else None

                if next_obs is None:
                    # Ultima vasca → recupero
                    is_rest = True
                elif next_obs.duration < config.normal_threshold:
                    # Seguita da vasca normale → recupero
                    is_rest = True
                elif next_obs.duration > config.rest_threshold:
                    # Seguita da altra vasca lunga → serie specifica
                    is_rest = False
                else:
                    # Contesto ambiguo → recupero
                    is_rest = True

        rest_flags.append(is_rest)

    return rest_flags


def evaluate_detection(
    observations: list[LengthObservation],
    predicted_flags: list[bool],
) -> dict[str, int]:
    """
    Valuta l'accuratezza del rilevamento rispetto alle annotazioni manuali.

    Args:
        observations: Osservazioni con annotazioni manuali (has_rest_after)
        predicted_flags: Flag predetti dall'algoritmo

    Returns:
        Dizionario con VP, FP, FN, VN e accuratezza
    """
    if len(observations) != len(predicted_flags):
        raise ValueError(
            f"Lunghezze diverse: {len(observations)} osservazioni, "
            f"{len(predicted_flags)} predizioni"
        )

    tp = fp = fn = tn = 0

    for obs, predicted in zip(observations, predicted_flags):
        actual = obs.has_rest_after

        if actual and predicted:
            tp += 1
        elif not actual and predicted:
            fp += 1
        elif actual and not predicted:
            fn += 1
        else:
            tn += 1

    total = tp + fp + fn + tn
    accuracy = (tp + tn) / total if total > 0 else 0.0

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "accuracy": accuracy,
    }