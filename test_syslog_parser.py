import importlib.util
import os
import unittest

# Load 'openwrt syslog viewer.py' dynamically due to spaces in filename
module_path = os.path.join(os.path.dirname(__file__), "openwrt syslog viewer.py")
spec = importlib.util.spec_from_file_location("syslog_viewer", module_path)
syslog_viewer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(syslog_viewer)

parse_syslog_line = syslog_viewer.parse_syslog_line


class TestSingboxParser(unittest.TestCase):
    def test_singbox_stripped_ansi_prefix(self):
        line = "<11> sing-box: [[38;5;227m2092255955[0m 5.0s] connection: open connection to api.telegram.org:443 using outbound/selector[Main-out]: dial tcp 95.85.242.73:443: i/o timeout"
        rec = parse_syslog_line(line, highlight_enabled=False)
        self.assertEqual(rec.component, "sing-box")
        expected = "connection: open connection to api.telegram.org:443 using outbound/selector[Main-out]: dial tcp 95.85.242.73:443: i/o timeout"
        self.assertEqual(rec.raw_message, expected)

    def test_singbox_raw_ansi_prefix(self):
        line = "<11> sing-box: [\x1b[38;5;227m2092255955\x1b[0m 5.0s] connection: open connection to api.telegram.org:443 using outbound/selector[Main-out]: dial tcp 95.85.242.73:443: i/o timeout"
        rec = parse_syslog_line(line, highlight_enabled=False)
        self.assertEqual(rec.component, "sing-box")
        expected = "connection: open connection to api.telegram.org:443 using outbound/selector[Main-out]: dial tcp 95.85.242.73:443: i/o timeout"
        self.assertEqual(rec.raw_message, expected)

    def test_singbox_no_ansi_prefix_with_duration(self):
        line = "<11> sing-box: [2092255955 5.0s] connection: open connection to host.com"
        rec = parse_syslog_line(line, highlight_enabled=False)
        self.assertEqual(rec.component, "sing-box")
        self.assertEqual(rec.raw_message, "connection: open connection to host.com")

    def test_singbox_id_only(self):
        line = "<11> sing-box: [2092255955] inbound/mixed[mixed-in]: inbound connection to 1.1.1.1:53"
        rec = parse_syslog_line(line, highlight_enabled=False)
        self.assertEqual(rec.component, "sing-box")
        self.assertEqual(rec.raw_message, "inbound/mixed[mixed-in]: inbound connection to 1.1.1.1:53")

    def test_singbox_non_connection_brackets_preserved(self):
        line = "<14> sing-box: [router] rule matched direct"
        rec = parse_syslog_line(line, highlight_enabled=False)
        self.assertEqual(rec.component, "sing-box")
        self.assertEqual(rec.raw_message, "[router] rule matched direct")

    def test_singbox_with_app_level(self):
        line = "<11> sing-box: [ERR] [[38;5;227m2092255955[0m 5.0s] connection: error"
        rec = parse_syslog_line(line, highlight_enabled=False)
        self.assertEqual(rec.component, "sing-box")
        self.assertEqual(rec.level, "ERR")
        self.assertEqual(rec.raw_message, "connection: error")

    def test_singbox_microseconds(self):
        line = "<14> sing-box: [2092255955 35µs] inbound/mixed: done"
        rec = parse_syslog_line(line, highlight_enabled=False)
        self.assertEqual(rec.component, "sing-box")
        self.assertEqual(rec.raw_message, "inbound/mixed: done")

    def test_other_daemon_brackets_preserved(self):
        line = "<14> hostapd: [12345678] STA authenticated"
        rec = parse_syslog_line(line, highlight_enabled=False)
        self.assertEqual(rec.component, "hostapd")
        self.assertEqual(rec.raw_message, "[12345678] STA authenticated")


class TestUniformRowHeight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_row_height_constant(self):
        self.assertEqual(syslog_viewer.ROW_HEIGHT, 26)

    def test_ansi_to_html_collapses_newlines(self):
        result = syslog_viewer.ansi_to_html("Line 1\nLine 2\r\nLine 3")
        self.assertNotIn("<br>", result)
        self.assertIn("Line 1 Line 2 Line 3", result)

    def test_delegate_size_hint_uniform_height(self):
        delegate = syslog_viewer.LogLineDelegate()
        model = syslog_viewer.LogTableModel()
        records = [
            syslog_viewer.LogRecord("12:00:00", "ERR", "proc", "", ""),
            syslog_viewer.LogRecord("12:00:01", "INFO", "proc", "Short msg", "Short msg"),
            syslog_viewer.LogRecord("12:00:02", "WARN", "proc", "A" * 500, "A" * 500),
        ]
        model.append_batch(records)

        for row in range(len(records)):
            for col in range(4):
                idx = model.index(row, col)
                hint = delegate.sizeHint(None, idx)
                self.assertEqual(
                    hint.height(),
                    syslog_viewer.ROW_HEIGHT,
                    f"Row {row} Col {col} sizeHint height is {hint.height()}, expected {syslog_viewer.ROW_HEIGHT}"
                )

    def test_model_tooltip_role(self):
        from PyQt6.QtCore import Qt
        model = syslog_viewer.LogTableModel()
        raw = "Detailed raw log with special symbols: /path/file?x=1"
        rec = syslog_viewer.LogRecord("12:00:00", "INFO", "test", "formatted", raw)
        model.append_batch([rec])

        idx3 = model.index(0, 3)
        self.assertEqual(model.data(idx3, Qt.ItemDataRole.ToolTipRole), raw)
        idx0 = model.index(0, 0)
        self.assertIsNone(model.data(idx0, Qt.ItemDataRole.ToolTipRole))


if __name__ == "__main__":
    unittest.main()
