#!/usr/bin/env python3
"""Baut aus diesem Projekt eine Roblox-Datei (Versteckspiel.rbxlx) – ohne Rojo.

Benutzung:  python3 build_rbxlx.py   ->  Versteckspiel.rbxlx (in Roblox Studio öffnen: Datei › Öffnen)

Die Zuordnung der Ordner steht in default.project.json, genau wie bei Rojo:
  *.server.lua  -> Script,  *.client.lua -> LocalScript,  *.lua -> ModuleScript,  Ordner -> Folder.
"""
import json
import os
import uuid
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Versteckspiel.rbxlx")


def ref():
    return "RBX" + uuid.uuid4().hex.upper()


def cdata(text):
    return "<![CDATA[" + text.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def item(cls, name, inner=""):
    props = f'<string name="Name">{escape(name)}</string>'
    return f'<Item class="{cls}" referent="{ref()}"><Properties>{props}</Properties>{inner}</Item>'


def script_info(filename):
    for suffix, cls in ((".server.lua", "Script"), (".client.lua", "LocalScript"), (".lua", "ModuleScript")):
        if filename.endswith(suffix):
            return filename[: -len(suffix)], cls
    return None, None


def script_item(name, cls, source):
    props = (
        f'<string name="Name">{escape(name)}</string>'
        '<bool name="Disabled">false</bool>'
        f'<ProtectedString name="Source">{cdata(source)}</ProtectedString>'
    )
    return f'<Item class="{cls}" referent="{ref()}"><Properties>{props}</Properties></Item>'


def folder_contents(path):
    out = []
    for entry in sorted(os.listdir(path)):
        full = os.path.join(path, entry)
        if os.path.isdir(full):
            out.append(item("Folder", entry, folder_contents(full)))
            continue
        name, cls = script_info(entry)
        if name:
            with open(full, encoding="utf-8") as f:
                out.append(script_item(name, cls, f.read()))
    return "".join(out)


def tree_xml(node, name):
    cls = node.get("$className", "Folder")
    inner = "".join(tree_xml(v, k) for k, v in node.items() if isinstance(v, dict) and not k.startswith("$"))
    if "$path" in node:
        inner += folder_contents(os.path.join(HERE, node["$path"]))
    return item(cls, name, inner)


def main():
    with open(os.path.join(HERE, "default.project.json"), encoding="utf-8") as f:
        tree = json.load(f)["tree"]
    services = "".join(tree_xml(v, k) for k, v in tree.items() if isinstance(v, dict) and not k.startswith("$"))
    services += item("Workspace", "Workspace")  # Die Karte entsteht beim Start im Spiel (MapBuilder)
    xml = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xsi:noNamespaceSchemaLocation="http://www.roblox.com/roblox.xsd" version="4">'
        '<Meta name="ExplicitAutoJoints">true</Meta>'
        "<External>null</External><External>nil</External>"
        f"{services}</roblox>"
    )
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(xml)
    print("Geschrieben:", OUT)


if __name__ == "__main__":
    main()
