"""Small helpers for ISO 20022 messages."""
from functools import lru_cache

from lxml import etree

from . import ROOT

MESSAGES = {"pain.001": "pain.001.001.09", "pain.002": "pain.002.001.10", "camt.053": "camt.053.001.08"}


def document(message):
    return etree.Element("Document", nsmap={None: f"urn:iso:std:iso:20022:tech:xsd:{MESSAGES[message]}"})


def put(parent, path, value=None, **attributes):
    """Add the last element of a path, creating the parents that are missing. Returns the new element."""
    *parents, name = path.split("/")
    for tag in parents:
        last = parent[-1] if len(parent) else None
        parent = last if last is not None and last.tag == tag else etree.SubElement(parent, tag)
    node = etree.SubElement(parent, name, **attributes)
    if value is not None:
        node.text = str(value)
    return node


def write(root):
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def load(data):
    """Parse without namespaces, so that paths read like the mapping sheet."""
    root = etree.fromstring(data, etree.XMLParser(resolve_entities=False, no_network=True, remove_blank_text=True))
    for node in root.iter():
        node.tag = etree.QName(node).localname
    return root


@lru_cache
def schema(message):
    return etree.XMLSchema(etree.parse(str(ROOT / "schemas" / f"{MESSAGES[message]}.xsd")))


def errors(message, data):
    """Differences from the published schema; an empty list means the file is valid."""
    s = schema(message)
    return [] if s.validate(etree.fromstring(data)) else [str(e.message) for e in s.error_log]


def leaf_paths(root):
    """Every element with a value, and every attribute, as a path below Document."""
    found = set()

    def walk(node, path):
        for name in node.attrib:
            found.add(f"{path}/@{name}")
        if len(node) == 0:
            found.add(path)
        for child in node:
            walk(child, f"{path}/{child.tag}" if path else child.tag)
    walk(root, "")
    return found
