from collections.abc import Callable

from mi_fitness_sync.activity.client import MiFitnessActivitiesClient
from mi_fitness_sync.auth.client import MiFitnessAuthClient
from mi_fitness_sync.auth.store import load_state, save_state
from mi_fitness_sync.exceptions import XiaomiApiError

from mi_fitness_sync.activity.fds import FDS_SPORT_RECORD_FILE_TYPE
from mi_fitness_sync.activity.utils import build_fds_suffix, find_fds_entry
from mi_fitness_sync.fds.downloader import download_and_parse_fds_file


class MiFitnessClient:
    """Adattatore per accedere ai dati Mi Fitness."""

    def __init__(
        self,
        timeout: int = 30,
        country_code: str | None = None,
        password_provider: Callable[[str], str] | None = None,
    ):
        self._timeout = timeout
        self._country_code = country_code
        self._password_provider = password_provider

        auth_state = load_state()

        if auth_state is None:
            raise RuntimeError(
                "Sessione Mi Fitness non trovata. "
                "Effettuare prima l'autenticazione."
            )

        self._auth_state = auth_state
        self._create_client()

    def _create_client(
        self
    ):
        self._client = MiFitnessActivitiesClient(
            self._auth_state,
            timeout=self._timeout,
            country_code=self._country_code,
        )

    def _refresh_authentication(
        self
    ):
        if self._password_provider is None:
            raise RuntimeError(
                "La sessione Mi Fitness è scaduta e non è configurato "
                "un provider per richiedere la password."
            )

        password = self._password_provider("Password Xiaomi: ")

        auth_client = MiFitnessAuthClient(timeout=self._timeout)

        login_session = auth_client.login_with_password(
            email=self._auth_state.email,
            password=password,
            device_id=self._auth_state.device_id,
        )

        self._auth_state = login_session.to_auth_state()
        save_state(self._auth_state)

        self._create_client()


    def list_activities(
        self,
        start_time: int | None,
        end_time: int | None,
        limit: int = 100,
        category: str | None = None,
    ):
        try:
            return self._client.list_activities(
                start_time=start_time,
                end_time=end_time,
                limit=limit,
                category=category,
            )

        except XiaomiApiError as exc:
            if "401 auth err." not in str(exc):
                raise

            self._refresh_authentication()

            return self._client.list_activities(
                start_time=start_time,
                end_time=end_time,
                limit=limit,
                category=category,
            )

    def iter_activities(
        self,
        start_time: int | None,
        end_time: int | None,
        limit: int | None = None,
        category: str | None = None,
    ):
        return self._client.iter_activities(
            start_time=start_time,
            end_time=end_time,
            limit=limit,
            category=category,
        )

    def get_activity_by_id(
        self,
        activity_id: str,
        search_window_seconds: int = 86400,
    ):
        return self._client.get_activity_by_id(
            activity_id,
            search_window_seconds=search_window_seconds,
        )

    def get_activity_detail(
        self,
        activity_or_id,
        include_sport_report: bool = True,
        include_recovery_rate: bool = True,
    ):
        return self._client.get_activity_detail(
            activity_or_id,
            include_sport_report=include_sport_report,
            include_recovery_rate=include_recovery_rate,
        )

    def get_decrypted_sport_record(
        self,
        source_activity,
        detail) -> bytes:
        """Recupera il payload FDS sportivo già decifrato.

        NOTA TECNICA: la libreria ``mi-fitness-sync`` (0.1.x) non espone una
        API pubblica per scaricare il solo file FDS "sport record" già
        decifrato. Qui si accede quindi ad attributi privati del client
        (``_fds_service``, ``_session``, ``_timeout``, ``_cache`` e
        ``_build_context``). Se la libreria cambiasse versione, questo metodo
        è il punto unico da rivedere: verificare prima se esiste una API
        pubblica equivalente (es. su ``ActivityFdsService``).
        """

        service = self._client._fds_service  # noqa: SLF001 - vedi docstring

        context = service._build_context(source_activity)

        if context is None:
            raise RuntimeError(
                "Impossibile costruire il contesto FDS dell'attività."
            )

        downloads = detail.raw_detail.get("fds_downloads", {})

        record_suffix = build_fds_suffix(
            sid=context.sid,
            timestamp=context.timestamp,
            timezone_offset=context.timezone_offset,
            sport_type=context.proto_type,
            file_type=FDS_SPORT_RECORD_FILE_TYPE,
        )

        fds_entry = find_fds_entry(
            downloads,
            record_suffix,
            context.timestamp,
        )

        if fds_entry is None:
            raise RuntimeError(
                "Record sportivo FDS non trovato."
            )

        cache_key = (
            f"{context.sid}_{FDS_SPORT_RECORD_FILE_TYPE}_"
            f"{record_suffix}_{context.timestamp}"
        )

        decrypted = download_and_parse_fds_file(
            service._session,
            fds_entry,
            lambda data: data,
            lambda: b"",
            timeout=service._timeout,
            cache=service._cache,
            cache_key=cache_key,
            entry_label="sport record",
            download_label="FDS sport record",
            decrypt_label="FDS sport record",
            parse_label="FDS sport record raw",
        )

        if not decrypted:
            raise RuntimeError(
                "Impossibile recuperare il payload FDS decifrato."
            )

        return decrypted
