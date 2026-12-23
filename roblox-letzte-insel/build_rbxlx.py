#!/usr/bin/env python3
"""Baut aus diesem Projekt eine Roblox-Datei (Die_letzte_Insel.rbxlx) – ohne Rojo.

Benutzung:  python3 build_rbxlx.py
Danach die Datei in Roblox Studio öffnen: Datei › Öffnen.

Die Zuordnung steht in default.project.json, wie bei Rojo:
  Ordner mit init.server.lua  -> Script (mit den übrigen Dateien als Kinder)
  Ordner mit init.client.lua  -> LocalScript
  Ordner ohne init-Datei      -> Folder
  *.server.lua -> Script, *.client.lua -> LocalScript, *.lua -> ModuleScript
"""
import json
import os
import uuid
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Die_letzte_Insel.rbxlx")

INIT_FILES = [("init.server.lua", "Script"), ("init.client.lua", "LocalScript"), ("init.lua", "ModuleScript")]
FILE_SUFFIXES = [(".server.lua", "Script"), (".client.lua", "LocalScript"), (".lua", "ModuleScript")]


def ref():
    return "RBX" + uuid.uuid4().hex.upper()


def cdata(text):
    return "<![CDATA[" + text.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def item(cls, name, children=""):
    props = f'<string name="Name">{escape(name)}</string>'
    return f'<Item class="{cls}" referent="{ref()}"><Properties>{props}</Properties>{children}</Item>'


def script_item(cls, name, source, children=""):
    props = (
        f'<string name="Name">{escape(name)}</string>'
        '<bool name="Disabled">false</bool>'
        f'<ProtectedString name="Source">{cdata(source)}</ProtectedString>'
    )
    return f'<Item class="{cls}" referent="{ref()}"><Properties>{props}</Properties>{children}</Item>'


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def directory_children(path):
    """Alle Einträge eines Ordners als XML, ohne die init-Datei (die ist der Ordner selbst)."""
    out = []
    init_names = {name for name, _ in INIT_FILES}
    for entry in sorted(os.listdir(path)):
        full = os.path.join(path, entry)
        if os.path.isdir(full):
            out.append(directory_node(entry, full))
            continue
        if entry in init_names:
            continue
        for suffix, cls in FILE_SUFFIXES:
            if entry.endswith(suffix):
                out.append(script_item(cls, entry[: -len(suffix)], read(full)))
                break
    return "".join(out)


def directory_node(name, path):
    for init_name, cls in INIT_FILES:
        init_path = os.path.join(path, init_name)
        if os.path.isfile(init_path):
            return script_item(cls, name, read(init_path), directory_children(path))
    return item("Folder", name, directory_children(path))


def tree_node(name, node):
    cls = node.get("$className", "Folder")
    children = []
    for key, value in node.items():
        if key.startswith("$") or not isinstance(value, dict):
            continue
        if "$path" in value:
            children.append(directory_node(key, os.path.join(HERE, value["$path"])))
        else:
            children.append(tree_node(key, value))
    return item(cls, name, "".join(children))


def main():
    with open(os.path.join(HERE, "default.project.json"), encoding="utf-8") as f:
        tree = json.load(f)["tree"]
    services = []
    for key, value in tree.items():
        if key.startswith("$") or not isinstance(value, dict):
            continue
        services.append(tree_node(key, value))
    services.append(item("Workspace", "Workspace"))  # Insel und Lobby entstehen beim Start (Server)
    xml = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xsi:noNamespaceSchemaLocation="http://www.roblox.com/roblox.xsd" version="4">'
        '<Meta name="ExplicitAutoJoints">true</Meta>'
        "<External>null</External><External>nil</External>"
        + "".join(services)
        + "</roblox>"
    )
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(xml)
    print("Geschrieben:", OUT)


if __name__ == "__main__":
    main()
