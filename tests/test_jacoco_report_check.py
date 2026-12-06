import unittest

from jacoco_report_check.cli import decide, run

DOCTYPE = '<!DOCTYPE report PUBLIC "-//JACOCO//DTD Report 1.1//EN" "report.dtd">'


def report(content="", attrs='name="a"'):
    return ("<report " + attrs + ">" + content + "</report>").encode("utf-8")


def pkg(content="", attrs='name="p"'):
    return report("<package " + attrs + ">" + content + "</package>")


def cls(content="", attrs='name="c"'):
    return pkg("<class " + attrs + ">" + content + "</class>")


def src(content="", attrs='name="s"'):
    return pkg("<sourcefile " + attrs + ">" + content + "</sourcefile>")


NAMED_BYTE_CASES = [
    ("minimal_no_doctype", b'<report name="a"/>', None),
    ("minimal_with_doctype", (DOCTYPE + '<report name="a"/>').encode("utf-8"), None),
    ("doctype_public_only", b'<!DOCTYPE report PUBLIC "-//JACOCO//DTD Report 1.1//EN"><report name="a"/>', "not-xml"),
    ("doctype_system_only", b'<!DOCTYPE report SYSTEM "report.dtd"><report name="a"/>', "doctype-public"),
    ("counter_type_lowercase", report('<counter type="line" missed="0" covered="0"/>'), "bad-type"),
    ("upper_root", b'<REPORT name="a"/>', "root"),
    ("session_non_numeric", report('<sessioninfo id="s" start="t0" dump="later"/>'), None),
    ("two_sessions", report('<sessioninfo id="s1" start="t0" dump="t1"/><sessioninfo id="s2" start="t2" dump="t3"/>'), None),
    ("packages_only", report('<package name="p1"/><package name="p2"/>'), None),
    ("groups_with_package", report('<group name="g"><package name="p"/></group>'), None),
    ("nested_groups", report('<group name="g1"><group name="g2"><package name="p"/></group></group>'), None),
    ("class_sourcefile_mix", pkg('<sourcefile name="s1"/><class name="c1"/><sourcefile name="s2"/><class name="c2"/>'), None),
    ("method_line_absent", cls('<method name="m" desc="()V"/>'), None),
    ("method_line_text", cls('<method name="m" desc="()V" line="abc"/>'), None),
    ("method_line_negative", cls('<method name="m" desc="()V" line="-1"/>'), None),
    ("method_line_empty", cls('<method name="m" desc="()V" line=""/>'), None),
    ("sourcefilename_absent", pkg('<class name="c"/>'), None),
    ("sourcefilename_empty", pkg('<class name="c" sourcefilename=""/>'), None),
    ("line_metrics_absent", src('<line nr="1"/>'), None),
    ("line_metrics_zero", src('<line nr="1" mi="0" ci="0" mb="0" cb="0"/>'), None),
    ("parent_sum_mismatch", report('<package name="p"><counter type="LINE" missed="1" covered="1"/></package><counter type="LINE" missed="99" covered="99"/>'), None),
    ("no_counters", report('<package name="p"><class name="c"><method name="m" desc="()V"/></class><sourcefile name="s"><line nr="1"/></sourcefile></package>'), None),
    ("duplicate_counter_type", report('<counter type="LINE" missed="0" covered="1"/><counter type="LINE" missed="2" covered="3"/>'), None),
    ("leading_zero_count", report('<counter type="LINE" missed="0007" covered="00"/>'), None),
    ("whitespace_between", b'<report name="a"> \t\r\n<package name="p"/> \t\r\n</report>', None),
    ("comment_between", report('<!-- note --><package name="p"/>'), None),
    ("pi_between", report('<?pi data?><package name="p"/>'), None),
    ("bom", b'\xef\xbb\xbf<report name="a"/>', None),
    ("space_name", b'<report name=" "/>', None),
    ("builtin_entity_name", b'<report name="a&amp;&lt;&gt;&apos;&quot;b"/>', None),
    ("nr_negative", src('<line nr="-1"/>'), None),
    ("nr_zero", src('<line nr="0"/>'), None),
    ("nr_min_int32", src('<line nr="-2147483648"/>'), None),
    ("count_max_int32", report('<counter type="LINE" missed="2147483647" covered="2147483647"/>'), None),
    ("empty_middle", b'<report name="a"><sessioninfo id="s" start="t0" dump="d"/><counter type="LINE" missed="0" covered="1"/></report>', None),
    ("empty_file", b"", "not-xml"),
    ("plain_text", b"hello world", "not-xml"),
    ("truncated", b'<report name="a"', "not-xml"),
    ("entity_decl", b'<!DOCTYPE report [<!ENTITY a "x">]><report name="a"/>', "entity"),
    ("entity_mixed_case", b'<!DOCTYPE report [<!EnTiTy a "x">]><report name="a"/>', "not-xml"),
    ("entity_utf16", '<!DOCTYPE report [<!ENTITY a "x">]><report name="a"/>'.encode("utf-16"), "entity"),
    ("bad_public", b'<!DOCTYPE report PUBLIC "-//WRONG//DTD Report 1.1//EN" "report.dtd"><report name="a"/>', "doctype-public"),
    ("bad_system", b'<!DOCTYPE report PUBLIC "-//JACOCO//DTD Report 1.1//EN" "other.dtd"><report name="a"/>', "doctype-system"),
    ("internal_subset", b'<!DOCTYPE report PUBLIC "-//JACOCO//DTD Report 1.1//EN" "report.dtd" [ ]><report name="a"/>', "doctype-subset"),
    ("doctype_name", b'<!DOCTYPE other PUBLIC "-//JACOCO//DTD Report 1.1//EN" "report.dtd"><report name="a"/>', "doctype-name"),
    ("root_package", b'<package name="p"/>', "root"),
    ("missing_report_name", b"<report/>", "missing-attribute"),
    ("empty_report_name", b'<report name=""/>', "empty-attribute"),
    ("unknown_attr", b'<report name="a" extra="1"/>', "unknown-attribute"),
    ("unknown_child", report("<unknown/>"), "unknown-element"),
    ("text_in_report", report("hello"), "text"),
    ("session_after_package", report('<package name="p"/><sessioninfo id="s" start="t" dump="d"/>'), "order"),
    ("counter_before_package", report('<counter type="LINE" missed="0" covered="0"/><package name="p"/>'), "order"),
    ("mixed_report", report('<group name="g"/><package name="p"/>'), "mixed"),
    ("mixed_group", report('<group name="g"><group name="g2"/><package name="p"/></group>'), "mixed"),
    ("session_missing_id", report('<sessioninfo start="t" dump="d"/>'), "missing-attribute"),
    ("session_missing_start", report('<sessioninfo id="s" dump="d"/>'), "missing-attribute"),
    ("session_missing_dump", report('<sessioninfo id="s" start="t"/>'), "missing-attribute"),
    ("session_empty_id", report('<sessioninfo id="" start="t" dump="d"/>'), "empty-attribute"),
    ("session_empty_start", report('<sessioninfo id="s" start="" dump="d"/>'), "empty-attribute"),
    ("session_empty_dump", report('<sessioninfo id="s" start="t" dump=""/>'), "empty-attribute"),
    ("session_child", report('<sessioninfo id="s" start="t" dump="d"><counter type="LINE" missed="0" covered="0"/></sessioninfo>'), "empty-element"),
    ("session_whitespace", report('<sessioninfo id="s" start="t" dump="d"> </sessioninfo>'), "empty-element"),
    ("counter_missing_type", report('<counter missed="0" covered="0"/>'), "missing-attribute"),
    ("counter_bad_type", report('<counter type="OTHER" missed="0" covered="0"/>'), "bad-type"),
    ("counter_missing_missed", report('<counter type="LINE" covered="0"/>'), "missing-attribute"),
    ("counter_missing_covered", report('<counter type="LINE" missed="0"/>'), "missing-attribute"),
    ("counter_negative_missed", report('<counter type="LINE" missed="-1" covered="0"/>'), "bad-integer"),
    ("counter_negative_covered", report('<counter type="LINE" missed="0" covered="-1"/>'), "bad-integer"),
    ("counter_plus", report('<counter type="LINE" missed="+1" covered="0"/>'), "bad-integer"),
    ("counter_float", report('<counter type="LINE" missed="1.5" covered="0"/>'), "bad-integer"),
    ("counter_empty_missed", report('<counter type="LINE" missed="" covered="0"/>'), "bad-integer"),
    ("counter_above_int32", report('<counter type="LINE" missed="2147483648" covered="0"/>'), "bad-integer"),
    ("counter_unicode_digit", report('<counter type="LINE" missed="\uff11" covered="0"/>'), "bad-integer"),
    ("counter_child", report('<counter type="LINE" missed="0" covered="0"><counter type="LINE" missed="0" covered="0"/></counter>'), "empty-element"),
    ("counter_unknown_attr", report('<counter type="LINE" missed="0" covered="0" extra="1"/>'), "unknown-attribute"),
    ("line_missing_nr", src("<line/>"), "missing-attribute"),
    ("line_nr_float", src('<line nr="1.5"/>'), "bad-integer"),
    ("line_nr_too_small", src('<line nr="-2147483649"/>'), "bad-integer"),
    ("line_mi_negative", src('<line nr="1" mi="-1"/>'), "bad-integer"),
    ("line_mi_float", src('<line nr="1" mi="1.5"/>'), "bad-integer"),
    ("line_child", src('<line nr="1"><line nr="2"/></line>'), "empty-element"),
    ("method_missing_name", cls('<method desc="()V"/>'), "missing-attribute"),
    ("method_missing_desc", cls('<method name="m"/>'), "missing-attribute"),
    ("method_empty_name", cls('<method name="" desc="()V"/>'), "empty-attribute"),
    ("method_empty_desc", cls('<method name="m" desc=""/>'), "empty-attribute"),
    ("group_empty_name", report('<group name=""/>'), "empty-attribute"),
    ("package_empty_name", report('<package name=""/>'), "empty-attribute"),
    ("class_empty_name", pkg('<class name=""/>'), "empty-attribute"),
    ("sourcefile_empty_name", pkg('<sourcefile name=""/>'), "empty-attribute"),
    ("group_missing_name", report("<group/>"), "missing-attribute"),
    ("package_missing_name", report("<package/>"), "missing-attribute"),
    ("class_missing_name", pkg("<class/>"), "missing-attribute"),
    ("sourcefile_missing_name", pkg("<sourcefile/>"), "missing-attribute"),
    ("method_under_package", pkg('<method name="m" desc="()V"/>'), "nesting"),
    ("line_under_class", cls('<line nr="1"/>'), "nesting"),
    ("class_under_group", report('<group name="g"><class name="c"/></group>'), "nesting"),
    ("class_under_report", report('<class name="c"/>'), "nesting"),
    ("package_under_class", cls('<package name="p2"/>'), "nesting"),
    ("group_under_package", pkg('<group name="g"/>'), "nesting"),
    ("session_under_group", report('<group name="g"><sessioninfo id="s" start="t" dump="d"/></group>'), "nesting"),
    ("sourcefile_under_class", cls('<sourcefile name="s"/>'), "nesting"),
    ("method_under_sourcefile", src('<method name="m" desc="()V"/>'), "nesting"),
    ("line_under_method", cls('<method name="m" desc="()V"><line nr="1"/></method>'), "nesting"),
    ("class_after_counter", pkg('<counter type="LINE" missed="0" covered="0"/><class name="c"/>'), "order"),
    ("method_after_counter", cls('<counter type="LINE" missed="0" covered="0"/><method name="m" desc="()V"/>'), "order"),
    ("line_after_counter", src('<counter type="LINE" missed="0" covered="0"/><line nr="1"/>'), "order"),
    ("package_after_counter_in_group", report('<group name="g"><counter type="LINE" missed="0" covered="0"/><package name="p"/></group>'), "order"),
    ("cdata_text", report("<![CDATA[text]]>"), "text"),
    ("undefined_entity", b'<report name="&foo;"/>', "not-xml"),
    ("xmlns", b'<report name="a" xmlns="urn:x"/>', "unknown-attribute"),
    (
        "all_six_types",
        report(
            "".join(
                '<counter type="' + t + '" missed="0" covered="1"/>'
                for t in ("INSTRUCTION", "BRANCH", "LINE", "COMPLEXITY", "METHOD", "CLASS")
            )
        ),
        None,
    ),
    ("counter_under_method", cls('<method name="m" desc="()V"><counter type="INSTRUCTION" missed="0" covered="1"/></method>'), None),
    ("mb_cb_only", src('<line nr="1" mb="2" cb="3"/>'), None),
    ("undefined_entity_doctype_attr", (DOCTYPE + '<report name="&foo;"/>').encode("utf-8"), "not-xml"),
    ("undefined_entity_doctype_text", (DOCTYPE + '<report name="a">&foo;</report>').encode("utf-8"), "not-xml"),
    ("long_zero_count", report('<counter type="LINE" missed="' + ("0" * 5000) + '" covered="0"/>'), None),
    ("long_leading_zero_value_one", report('<counter type="LINE" missed="' + ("0" * 5000) + '1" covered="0"/>'), None),
    ("long_nonzero_count", report('<counter type="LINE" missed="' + ("9" * 5000) + '" covered="0"/>'), "bad-integer"),
    ("long_zero_nr", src('<line nr="' + ("0" * 5000) + '"/>'), None),
    ("long_leading_zero_nr_one", src('<line nr="' + ("0" * 5000) + '1"/>'), None),
    ("long_nonzero_nr", src('<line nr="' + ("9" * 5000) + '"/>'), "bad-integer"),
    ("entity_in_comment", b'<report name="a"><!-- <!ENTITY a "x"> --></report>', None),
    ("entity_in_cdata", b'<report name="a"><![CDATA[<!ENTITY a "x">]]></report>', "text"),
    ("tie_mixed_over_order", b'<report name="a"><group name="g"/><counter type="LINE" missed="0" covered="0"/><package name="p"/></report>', "mixed"),
    ("tie_nesting_over_order", b'<report name="a"><counter type="LINE" missed="0" covered="0"/><class name="c"/></report>', "nesting"),
    ("tie_nesting_over_attribute", b'<report name="a"><class name="c" extra="1"/></report>', "nesting"),
    ("tie_unknown_over_missing", b'<report name="a"><counter extra="1" covered="0"/></report>', "unknown-attribute"),
    ("tie_type_over_integer", b'<report name="a"><counter type="line" missed="-1" covered="0"/></report>', "bad-type"),
    ("empty_cdata_in_session", b'<report name="a"><sessioninfo id="s" start="t" dump="d"><![CDATA[]]></sessioninfo></report>', None),
    ("comment_in_empty", b'<report name="a"><sessioninfo id="s" start="t" dump="d"><!--x--></sessioninfo></report>', None),
    ("pi_in_empty", b'<report name="a"><sessioninfo id="s" start="t" dump="d"><?x y?></sessioninfo></report>', None),
    ("nbsp_text", '<report name="a">\u00a0</report>'.encode("utf-8"), "text"),
    ("utf16_ok", '<report name="a"/>'.encode("utf-16"), None),
    ("numeric_char_ref", b'<report name="&#' + b'65;"/>', None),
]


class ReportTests(unittest.TestCase):
    def test_all_named_byte_cases(self) -> None:
        for case_name, data, expected_code in NAMED_BYTE_CASES:
            with self.subTest(case=case_name):
                self.assertEqual(decide(data), expected_code)
                out_lines = []
                err_lines = []
                status = run(["jacoco-report-check", "report.xml"], lambda _path: data, out_lines.append, err_lines.append)
                if expected_code is None:
                    self.assertEqual((status, "".join(out_lines), "".join(err_lines)), (0, "ok\n", ""))
                else:
                    self.assertEqual((status, "".join(out_lines), "".join(err_lines)), (1, "fail: " + expected_code + "\n", ""))

    def test_cli_arg_and_io_cases(self) -> None:
        def raise_oserror(_path: str) -> bytes:
            raise OSError("unreadable")

        cases = [
            ("no_args", ["jacoco-report-check"], raise_oserror, 2, "", "usage: jacoco-report-check FILE\n"),
            ("two_args", ["jacoco-report-check", "a.xml", "b.xml"], raise_oserror, 2, "", "usage: jacoco-report-check FILE\n"),
            ("missing_file", ["jacoco-report-check", "missing.xml"], raise_oserror, 2, "fail: unreadable\n", ""),
            ("directory", ["jacoco-report-check", "."], raise_oserror, 2, "fail: unreadable\n", ""),
        ]
        for case_name, argv, reader, expected_status, expected_out, expected_err in cases:
            with self.subTest(case=case_name):
                out_lines = []
                err_lines = []
                status = run(argv, reader, out_lines.append, err_lines.append)
                self.assertEqual((status, "".join(out_lines), "".join(err_lines)), (expected_status, expected_out, expected_err))

    def test_document_encodings(self) -> None:
        for codec in ("utf-16-be", "utf-16-le"):
            declaration = '<?xml version="1.0" encoding="UTF-16"?>'
            for value, expected in [("good", None), ("&bogus;", "not-xml")]:
                data = (declaration + DOCTYPE + '<report name="' + value + '"/>').encode(codec)
                with self.subTest(codec=codec, value=value):
                    self.assertEqual(decide(data), expected)
            for prefix in ("", DOCTYPE):
                for value, expected in [("&amp;", None), ("&bogus;", "not-xml")]:
                    data = (prefix + '<report name="' + value + '"/>').encode(codec)
                    with self.subTest(codec=codec, prefix=prefix, value=value):
                        self.assertEqual(decide(data), expected)
        iso_data = ('<?xml version="1.0" encoding="ISO-8859-1"?><report name="café"/>').encode("iso-8859-1")
        self.assertIsNone(decide(iso_data))
        utf16_be_bom = b"\xfe\xff" + '<report name="a"/>'.encode("utf-16-be")
        self.assertIsNone(decide(utf16_be_bom))
        self.assertIsNone(decide(src('<line nr="-0"/>')))


if __name__ == "__main__":
    unittest.main()
