import unittest

from akita import ipscope
from akita.preview import table_from_json


class IpscopeTest(unittest.TestCase):
    def test_classify(self):
        c = ipscope.classify
        self.assertEqual(c("8.8.8.8"), ("ipv4", "8.8.8.8"))
        self.assertEqual(c("[2001:db8::1]"), ("ipv6", "2001:db8::1"))
        self.assertEqual(c("as5617"), ("asn", "AS5617"))
        self.assertEqual(c("Jan.Kowalski@Example.PL"), ("email", "jan.kowalski@example.pl"))
        self.assertEqual(c("https://www.wp.pl/a?b=1"), ("domain", "www.wp.pl"))
        self.assertEqual(c("Example.com."), ("domain", "example.com"))
        for bad in ("", "not a domain", "999.1.1.1x", "a@b"):
            with self.subTest(bad=bad), self.assertRaises(SystemExit):
                c(bad)

    def test_ptr(self):
        self.assertEqual(ipscope.ptr_name("1.2.3.4"), "4.3.2.1.in-addr.arpa")

    def test_report_helpers_and_table(self):
        r = ipscope.Report("x.pl", "domain")
        r.f("DNS (DoH)", "A", ["1.1.1.1", "2.2.2.2"])
        r.f("DNS (DoH)", "pusty", [])
        r.rel("x.pl", "wskazuje na", "1.1.1.1", "DNS")
        self.assertEqual(r.findings, [{"source": "DNS (DoH)", "field": "A", "value": "1.1.1.1, 2.2.2.2"}])
        t = table_from_json({"target": "x.pl", "type": "domain", "findings": r.findings, "relations": r.relations,
                             "sekcje": {"dns": {"A": ["1.1.1.1"]}}})
        self.assertEqual(t["columns"], ["source", "field", "value"])
        self.assertEqual(t["summary"], {"target": "x.pl", "type": "domain"})


if __name__ == "__main__":
    unittest.main()
