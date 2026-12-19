# cli.py


from getpass import getpass

from mifitness_analyzer.core.date_utils import parse_date
from mifitness_analyzer.services.mi_fitness_client import MiFitnessClient

from mifitness_analyzer.application.swimming_analysis import SwimmingAnalysisApplication



def print_activities(activities):
    """Stampa un riepilogo delle attività."""

    print("\nATTIVITÀ TROVATE")
    print("-" * 75)

    for activity in activities:
        time = activity.start_time.strftime("%H:%M")

        distance = (
            f"{activity.distance_meters:.0f} m"
            if activity.distance_meters is not None
            else "N/D"
        )

        heart_rate = (
            f"{activity.avg_heart_rate:.0f} bpm"
            if activity.avg_heart_rate is not None
            else "N/D"
        )

        print(
            f"{time} | "
            f"{activity.sport:<20} | "
            f"{activity.duration_formatted} | "
            f"{distance:>8} | "
            f"FC media: {heart_rate}"
        )

    print("-" * 75)


def select_activity(activities):
    """Permette di selezionare un'attività."""

    if not activities:
        return None

    if len(activities) == 1:
        return activities[0]

    print("\nSELEZIONA UN'ATTIVITÀ")

    for index, activity in enumerate(activities, start=1):
        time = activity.start_time.strftime("%H:%M")

        print(
            f"{index}. {activity.sport} | "
            f"{time} | {activity.duration_formatted}"
        )

    while True:
        choice = input(
            f"\nSeleziona un'attività (1-{len(activities)}): "
        )

        try:
            index = int(choice)

            if 1 <= index <= len(activities):
                return activities[index - 1]

        except ValueError:
            pass

        print("Scelta non valida. Riprova.")


def main():
    print("=" * 40)
    print("       MiFitness Analyzer")
    print("=" * 40)

    while True:
        # NOTE: data fissa usata volontariamente per test rapidi in CLI.
        date_input = "18/12/2026"  # TODO: ripristinare input() al termine dei test
        # date_input = input("\nInserisci la data dell'allenamento (GG/MM/AAAA): ")

        try:
            target_date = parse_date(date_input)
            break
        except ValueError as exc:
            print(f"Errore: {exc}")

    print(f"\nData selezionata: {target_date.strftime('%d/%m/%Y')}")
    client = MiFitnessClient(password_provider=getpass)
    application = SwimmingAnalysisApplication(client)

    print("\nRicerca attività in corso...")
    activities = application.activities_for_date(target_date)

    if not activities:
        print("Nessuna attività trovata nella data selezionata.")
        return

    print_activities(activities)

    selected_activity = select_activity(activities)

    if selected_activity is None:
        print("Nessuna attività selezionata.")
        return

    print("\nATTIVITÀ SELEZIONATA")
    print(
        f"{selected_activity.sport} | "
        f"{selected_activity.start_time.strftime('%H:%M')} | "
        f"{selected_activity.duration_formatted}"
    )

    try:
        report = application.analyze(selected_activity)
    except Exception as exc:
        print(f"\nErrore durante l'analisi dell'attività: {exc}")
        return

    print(report, end="")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nOperazione interrotta dall'utente.")
