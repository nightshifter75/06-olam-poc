#!/usr/bin/env python3
"""Create the six job templates and the workflow via the OLAM API.

Run on the control node:
    export OLAM_ADMIN_PASSWORD='...'
    python3 create_templates.py
"""

import base64
import json
import os
import ssl
import sys
import urllib.parse
import urllib.request

BASE = "https://localhost/api/v2"
PASSWORD = os.environ.get("OLAM_ADMIN_PASSWORD")
if not PASSWORD:
    sys.exit("OLAM_ADMIN_PASSWORD is not set.")

CTX = ssl._create_unverified_context()  # self-signed cert, localhost only
AUTH = "Basic " + base64.b64encode(f"admin:{PASSWORD}".encode()).decode()


def call(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Authorization", AUTH)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, context=CTX) as resp:
            body = resp.read().decode()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {path} -> HTTP {e.code}\n{e.read().decode()}")


def find(path, name, required=True):
    data = call("GET", f"{path}?name={urllib.parse.quote(name)}")
    exact = [r for r in data.get("results", []) if r.get("name") == name]
    if len(exact) == 1:
        return exact[0]
    if required:
        sys.exit(f"Expected one '{name}' in {path}, found {len(exact)}.")
    return None


org = find("/organizations/", "Default")
inventory = find("/inventories/", "lab")
project = find("/projects/", "olam-poc-git")
credential = find("/credentials/", "lab")

TEMPLATES = [
    ("01-facts-git",      "01_facts.yml",                      False),
    ("02-sudo-git",       "02_passwordless_sudo_for_user.yml", True),
    ("03-packages-git",   "03_install_packages.yml",           True),
    ("04-config-git",     "04_set_configuration_files.yml",    False),
    ("05-update-git",     "05_system-wide_package_update.yml", True),
    ("06-escalation-git", "06_privilege_escalation.yml",       False),
]

template_ids = []
for name, playbook, become in TEMPLATES:
    jt = find("/job_templates/", name, required=False)
    if not jt:
        jt = call("POST", "/job_templates/", {
            "name": name,
            "job_type": "run",
            "inventory": inventory["id"],
            "project": project["id"],
            "playbook": playbook,
            "limit": "",
            "ask_limit_on_launch": False,
            "become_enabled": become,
        })
        print(f"Created job template {name} (id={jt['id']})")
    creds = call("GET", f"/job_templates/{jt['id']}/credentials/")
    if credential["id"] not in [c["id"] for c in creds.get("results", [])]:
        call("POST", f"/job_templates/{jt['id']}/credentials/",
             {"id": credential["id"]})
    template_ids.append(jt["id"])

workflow = find("/workflow_job_templates/", "00-full-poc-git", required=False)
if not workflow:
    workflow = call("POST", "/workflow_job_templates/", {
        "name": "00-full-poc-git",
        "organization": org["id"],
    })
    print(f"Created workflow 00-full-poc-git (id={workflow['id']})")

nodes = call("GET", f"/workflow_job_templates/{workflow['id']}/workflow_nodes/")
if nodes.get("count", 0) > 0:
    print("Workflow already has nodes, leaving it as is.")
    sys.exit(0)

node_ids = []
for jt_id in template_ids:
    node = call("POST",
                f"/workflow_job_templates/{workflow['id']}/workflow_nodes/",
                {"unified_job_template": jt_id})
    node_ids.append(node["id"])

for current, nxt in zip(node_ids, node_ids[1:]):
    call("POST", f"/workflow_job_template_nodes/{current}/success_nodes/",
         {"id": nxt})

print("Done: six job templates and workflow 00-full-poc-git are ready.")
