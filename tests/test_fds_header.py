import unittest

from mifitness_analyzer.parsers.fds_header import parse_fds_header


class TestFDSHeader(unittest.TestCase):

    def setUp(self):
        self.payload = bytes.fromhex(
            "3c 94 1a 6b 04 03 09 00 ff fe 1f"
        ) + b"BODY"

    def test_parse_header(self):
        header = parse_fds_header(self.payload, 3)

        self.assertEqual(header.timestamp, 1796903996)
        self.assertEqual(header.timezone_offset_minutes, 60)
        self.assertEqual(header.version, 3)
        self.assertEqual(header.sport_type, 9)
        self.assertEqual(header.reserved_byte, 0)
        self.assertEqual(header.data_valid, bytes.fromhex("ff fe 1f"))

    def test_body_is_separated(self):
        header = parse_fds_header(self.payload, 3)

        self.assertEqual(header.body_data, b"BODY")

    def test_payload_too_short(self):
        with self.assertRaises(ValueError):
            parse_fds_header(b"\x00" * 10, 3)

    def test_invalid_data_valid_length(self):
        with self.assertRaises(ValueError):
            parse_fds_header(self.payload, -1)

    def test_wrong_payload_type(self):
        with self.assertRaises(TypeError):
            parse_fds_header("payload", 3)


if __name__ == "__main__":
    unittest.main()
