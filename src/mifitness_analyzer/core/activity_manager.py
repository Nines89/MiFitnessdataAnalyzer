from datetime import date

from mifitness_analyzer.core.models import Activity


class ActivityManager:
    """Gestisce in memoria le attivitÃ  giÃ  convertite."""

    def __init__(self):
        self._activities: dict[str, Activity] = {}

    def add_activity(self, activity: Activity) -> None:
        """Registra un'attivitÃ , evitando duplicati."""
        if activity.activity_id in self._activities:
            raise ValueError(f"AttivitÃ  giÃ  presente: {activity.activity_id}")
        self._activities[activity.activity_id] = activity

    def get_activity(self, activity_id: str) -> Activity | None:
        """Recupera un'attivitÃ  tramite identificativo."""
        return self._activities.get(activity_id)

    def get_activities_by_date(self, target_date: date) -> list[Activity]:
        """Restituisce le attivitÃ  iniziate nella data richiesta."""
        activities = [
            activity
            for activity in self._activities.values()
            if activity.start_time.date() == target_date
        ]
        return sorted(activities, key=lambda activity: activity.start_time)

    def get_all_activities(self) -> list[Activity]:
        """Restituisce tutte le attivitÃ  in ordine cronologico."""
        return sorted(self._activities.values(), key=lambda activity: activity.start_time)

    def __len__(self) -> int:
        return len(self._activities)
