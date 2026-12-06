"""Validate the shape of a saved JaCoCo report."""
import re
import sys
from typing import Callable, Optional, Sequence
from xml.parsers import expat

PUBLIC = "-//JACOCO//DTD Report 1.1//EN"
SYSTEM = "report.dtd"
ATTRS = {
    "report": ({"name"}, {"name"}),
    "group": ({"name"}, {"name"}),
    "package": ({"name"}, {"name"}),
    "class": ({"name", "sourcefilename"}, {"name"}),
    "method": ({"name", "desc", "line"}, {"name", "desc"}),
    "sourcefile": ({"name"}, {"name"}),
    "line": ({"nr", "mi", "ci", "mb", "cb"}, {"nr"}),
    "counter": ({"type", "missed", "covered"}, {"type", "missed", "covered"}),
    "sessioninfo": ({"id", "start", "dump"}, {"id", "start", "dump"}),
}
CHILDREN = {
    "report": {"sessioninfo": 0, "group": 1, "package": 1, "counter": 2},
    "group": {"group": 0, "package": 0, "counter": 1},
    "package": {"class": 0, "sourcefile": 0, "counter": 1},
    "class": {"method": 0, "counter": 1},
    "method": {"counter": 0},
    "sourcefile": {"line": 0, "counter": 1},
    "line": {},
    "counter": {},
    "sessioninfo": {},
}
EMPTY_ELEMENTS = {"sessioninfo", "counter", "line"}
PRIORITY = (
    "entity",
    "not-xml",
    "doctype-name",
    "doctype-public",
    "doctype-system",
    "doctype-subset",
    "root",
    "unknown-element",
    "nesting",
    "mixed",
    "order",
    "unknown-attribute",
    "missing-attribute",
    "empty-attribute",
    "bad-type",
    "bad-integer",
    "empty-element",
    "text",
)
TYPES = {"INSTRUCTION", "BRANCH", "LINE", "COMPLEXITY", "METHOD", "CLASS"}
REF = re.compile(r"&(?!amp;|lt;|gt;|apos;|quot;|#[0-9]+;|#x[0-9a-fA-F]+;)")
IGNORE = re.compile(r"<!--.*?-->|<!\[CDATA\[.*?\]\]>|<\?.*?\?>", re.DOTALL)


def valid_integer(value: str, signed: bool = False) -> bool:
    negative = signed and value.startswith("-")
    digits = value[1:] if negative else value
    if not digits or any(c not in "0123456789" for c in digits):
        return False
    digits = digits.lstrip("0") or "0"
    limit = "2147483648" if negative else "2147483647"
    return len(digits) < len(limit) or (len(digits) == len(limit) and digits <= limit)


def detect_codec(data: bytes, declared_encoding: Optional[str]) -> str:
    if data.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        return "utf-32"
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16"
    if data.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    if data.startswith((b"\x00<", b"\x00 ", b"\x00\t", b"\x00\r", b"\x00\n")):
        return "utf-16-be"
    if data.startswith((b"<\x00", b" \x00", b"\t\x00", b"\r\x00", b"\n\x00")):
        return "utf-16-le"
    return declared_encoding or "utf-8"


def decide(data: bytes) -> Optional[str]:
    errors = set()
    stack = []
    parser = expat.ParserCreate()
    encoding = [None]

    def xml_decl(version, declared_encoding, standalone):
        encoding[0] = declared_encoding

    def doctype(name, system, public, subset):
        if name != "report":
            errors.add("doctype-name")
        if public != PUBLIC:
            errors.add("doctype-public")
        if system != SYSTEM:
            errors.add("doctype-system")
        if subset:
            errors.add("doctype-subset")

    def external_entity(*_args):
        errors.add("entity")
        return 0

    def start(name, attrs):
        if not stack:
            if name != "report":
                errors.add("root")
        else:
            parent = stack[-1]
            parent_children = CHILDREN.get(parent[0], {})
            if parent[0] in EMPTY_ELEMENTS:
                errors.add("empty-element")
            elif name in ATTRS and name not in parent_children:
                errors.add("nesting")
            if name in parent_children:
                if parent[0] in ("report", "group") and name in ("group", "package"):
                    parent[2].add(name)
                    if len(parent[2]) == 2:
                        errors.add("mixed")
                rank = parent_children[name]
                if rank < parent[1]:
                    errors.add("order")
                parent[1] = max(parent[1], rank)
        if name not in ATTRS:
            errors.add("unknown-element")
        else:
            allowed, required = ATTRS[name]
            if set(attrs) - allowed:
                errors.add("unknown-attribute")
            if required - set(attrs):
                errors.add("missing-attribute")
            for key in required & set(attrs):
                if not attrs[key] and key not in {"nr", "missed", "covered", "type"}:
                    errors.add("empty-attribute")
            if name == "counter":
                if "type" in attrs and attrs["type"] not in TYPES:
                    errors.add("bad-type")
                for key in ("missed", "covered"):
                    if key in attrs and not valid_integer(attrs[key]):
                        errors.add("bad-integer")
            if name == "line":
                for key in ("nr", "mi", "ci", "mb", "cb"):
                    if key in attrs and not valid_integer(attrs[key], signed=key == "nr"):
                        errors.add("bad-integer")
        stack.append([name, -1, set()])

    def end(name):
        stack.pop()

    def chars(value):
        if stack and value:
            if stack[-1][0] in EMPTY_ELEMENTS:
                errors.add("empty-element")
            elif any(c not in " \t\r\n" for c in value):
                errors.add("text")

    parser.XmlDeclHandler = xml_decl
    parser.StartDoctypeDeclHandler = doctype
    parser.EntityDeclHandler = lambda *args: errors.add("entity")
    parser.ExternalEntityRefHandler = external_entity
    parser.SkippedEntityHandler = lambda *args: errors.add("not-xml")
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = chars
    try:
        parser.Parse(data, True)
        # Expat can skip undeclared entities when a report has an external DTD.
        document = data.decode(detect_codec(data, encoding[0]))
        if REF.search(IGNORE.sub("", document)):
            errors.add("not-xml")
    except (expat.ExpatError, UnicodeError, LookupError):
        errors.add("not-xml")
    return next((code for code in PRIORITY if code in errors), None)


def run(
    argv: Sequence[str],
    read: Callable[[str], bytes],
    out: Callable[[str], object],
    err: Callable[[str], object],
) -> int:
    if len(argv) != 2:
        err("usage: jacoco-report-check FILE\n")
        return 2
    try:
        data = read(argv[1])
    except OSError:
        out("fail: unreadable\n")
        return 2
    code = decide(data)
    out("fail: " + code + "\n" if code else "ok\n")
    return 1 if code else 0


def main() -> int:
    def read(path: str) -> bytes:
        with open(path, "rb") as report:
            return report.read()

    return run(sys.argv, read, sys.stdout.write, sys.stderr.write)
