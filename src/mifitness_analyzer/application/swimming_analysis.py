# application/swimming_analysis.py

from datetime import date

from mifitness_analyzer.application.activity_catalog import ActivityCatalog
from mifitness_analyzer.application.swimming_workflow import SwimmingActivityWorkflow
from mifitness_analyzer.core.models import Activity
from mifitness_analyzer.reports.swimming_report import render_swimming_report


class SwimmingAnalysisApplication:
    """Coordinates listing, selected activity decoding, and reporting."""

    def __init__(self, client):
        self._catalog = ActivityCatalog(client)
        self._workflow = SwimmingActivityWorkflow(client)

    def activities_for_date(self, target_date: date) -> list[Activity]:
        return self._catalog.for_date(target_date)

    SUPPORTED_SPORTS = frozenset({"swim", "swimming"})

    def analyze(self, activity: Activity) -> str:
        sport = (activity.sport or "").strip().casefold()
        if sport not in self.SUPPORTED_SPORTS:
            raise ValueError(
                f"Sport non supportato dall'analisi attuale: "
                f"{activity.sport}. Supportato: swimming."
            )

        source_activity = self._catalog.source_for(activity.activity_id)
        decoded = self._workflow.decode(activity, source_activity)
        return render_swimming_report(
            decoded.header,
            decoded.segment,
            decoded.records,
            activity.duration_seconds,
        )
