from getpass import getpass
from mifitness_analyzer.application.activity_catalog import ActivityCatalog
from mifitness_analyzer.core.date_utils import parse_date
from mifitness_analyzer.services.mi_fitness_client import MiFitnessClient


def debug_catalog(date_text):
    client = MiFitnessClient(password_provider=getpass)
    catalog = ActivityCatalog(client)

    target_date = parse_date(date_text)
    print(f"\nRicerca attività per: {target_date}")
    print("=" * 70)

    # Prova a trovare attività per la data
    activities = catalog.for_date(target_date)

    print(f"\nAttività trovate: {len(activities)}")

    if not activities:
        print("Nessuna attività trovata per questa data.")
        print("\nProvo a cercare attività recenti...")

        # Prova a cercare attività degli ultimi 7 giorni
        from datetime import timedelta
        for days_back in range(7):
            check_date = target_date - timedelta(days=days_back)
            recent_activities = catalog.for_date(check_date)
            if recent_activities:
                print(f"\n{check_date}: {len(recent_activities)} attività")
                for act in recent_activities:
                    print(
                        f"  - {act.start_time} | Sport: '{act.sport}' | ID: {act.activity_id}"
                    )
        return

    print("\nDettagli attività:")
    for act in activities:
        print(f"  Data/Ora: {act.start_time}")
        print(f"  Sport: '{act.sport}'")
        print(f"  Activity ID: {act.activity_id}")
        print(f"  Durata: {getattr(act, 'duration', 'N/A')}")
        print(f"  Distanza: {getattr(act, 'distance', 'N/A')}")
        print("-" * 70)


if __name__ == "__main__":
    debug_catalog("18/12/2026")