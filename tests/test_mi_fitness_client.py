import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from mifitness_analyzer.services.mi_fitness_client import MiFitnessClient


class TestAuthenticationRefresh(unittest.TestCase):
    def make_client(self, password_provider=None):
        client = MiFitnessClient.__new__(MiFitnessClient)
        client._timeout = 30
        client._country_code = None
        client._password_provider = password_provider
        client._auth_state = SimpleNamespace(email="user@example.test", device_id="device")
        client._create_client = Mock()
        return client

    def test_requires_password_provider_for_expired_session(self):
        client = self.make_client()

        with self.assertRaisesRegex(RuntimeError, "non è configurato"):
            client._refresh_authentication()

    @patch("mifitness_analyzer.services.mi_fitness_client.save_state")
    @patch("mifitness_analyzer.services.mi_fitness_client.MiFitnessAuthClient")
    def test_uses_caller_provider_and_persists_refreshed_state(
        self,
        auth_client_type,
        save_state,
    ):
        refreshed_state = object()
        login_session = Mock()
        login_session.to_auth_state.return_value = refreshed_state
        auth_client_type.return_value.login_with_password.return_value = login_session
        provider = Mock(return_value="secret")
        client = self.make_client(provider)

        client._refresh_authentication()

        provider.assert_called_once_with("Password Xiaomi: ")
        auth_client_type.return_value.login_with_password.assert_called_once_with(
            email="user@example.test",
            password="secret",
            device_id="device",
        )
        save_state.assert_called_once_with(refreshed_state)
        self.assertIs(client._auth_state, refreshed_state)
        client._create_client.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
