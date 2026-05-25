import os
from typing import Any

import requests
from flask import Flask, jsonify, render_template, request, redirect, url_for, flash
from sqlalchemy import create_engine, text

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

DB_HOST = os.environ.get("DB_HOST", "db")
DB_PORT = os.environ.get("DB_PORT", "3306")
MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "asset_ledger")
MYSQL_USER = os.environ.get("MYSQL_USER", "asset_user")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "asset_password")

DATABASE_URL = (
    f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{MYSQL_DATABASE}?charset=utf8mb4"
)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

PVE_CONFIGS = [
    {
        "name": os.environ.get("PVE1_NAME", ""),
        "url": os.environ.get("PVE1_URL", ""),
        "user": os.environ.get("PVE1_USER", ""),
        "token_id": os.environ.get("PVE1_TOKEN_ID", ""),
        "token_secret": os.environ.get("PVE1_TOKEN_SECRET", ""),
        "node": os.environ.get("PVE1_NODE", ""),
    },
    {
        "name": os.environ.get("PVE2_NAME", ""),
        "url": os.environ.get("PVE2_URL", ""),
        "user": os.environ.get("PVE2_USER", ""),
        "token_id": os.environ.get("PVE2_TOKEN_ID", ""),
        "token_secret": os.environ.get("PVE2_TOKEN_SECRET", ""),
        "node": os.environ.get("PVE2_NODE", ""),
    },
    {
        "name": os.environ.get("PVE3_NAME", ""),
        "url": os.environ.get("PVE3_URL", ""),
        "user": os.environ.get("PVE3_USER", ""),
        "token_id": os.environ.get("PVE3_TOKEN_ID", ""),
        "token_secret": os.environ.get("PVE3_TOKEN_SECRET", ""),
        "node": os.environ.get("PVE3_NODE", ""),
    },
]

def get_pve_headers(user: str, token_id: str, token_secret: str) -> dict[str, str]:
    return {
        "Authorization": f"PVEAPIToken={user}!{token_id}={token_secret}"
    }

def fetch_qemu_list(pve: dict[str, str]) -> list[dict[str, Any]]:
    if not all([
        pve["name"],
        pve["url"],
        pve["user"],
        pve["token_id"],
        pve["token_secret"],
        pve["node"],
    ]):
        return []

    api_url = f'{pve["url"]}/api2/json/nodes/{pve["node"]}/qemu'
    response = requests.get(
        api_url,
        headers=get_pve_headers(pve["user"], pve["token_id"], pve["token_secret"]),
        verify=False,
        timeout=10,
    )
    response.raise_for_status()
    data = response.json().get("data", [])

    result = []
    for vm in data:
        result.append({
            "proxmox_name": pve["name"],
            "vmid": vm.get("vmid"),
            "name": vm.get("name", ""),
            "status": vm.get("status", ""),
            "cpus": vm.get("cpus", 0),
            "maxmem": vm.get("maxmem", 0),
            "mem": vm.get("mem", 0),
            "maxdisk": vm.get("maxdisk", 0),
            "disk": vm.get("disk", 0),
            "uptime": vm.get("uptime", 0),
        })
    return result

def load_notes_map() -> dict[tuple[str, int], dict[str, str]]:
    sql = text("""
        SELECT proxmox_name, vmid, role_name, ip_address, note
        FROM server_notes
    """)
    notes: dict[tuple[str, int], dict[str, str]] = {}
    with engine.connect() as conn:
        rows = conn.execute(sql).mappings().all()
        for row in rows:
            notes[(row["proxmox_name"], row["vmid"])] = {
                "role_name": row["role_name"] or "",
                "ip_address": row["ip_address"] or "",
                "note": row["note"] or "",
            }
    return notes

def get_vm_note(proxmox_name: str, vmid: int) -> dict[str, str] | None:
    sql = text("""
        SELECT proxmox_name, vmid, vm_name, role_name, ip_address, note
        FROM server_notes
        WHERE proxmox_name = :proxmox_name AND vmid = :vmid
        LIMIT 1
    """)
    with engine.connect() as conn:
        row = conn.execute(
            sql,
            {"proxmox_name": proxmox_name, "vmid": vmid}
        ).mappings().first()
        return dict(row) if row else None


def upsert_vm_note(
    proxmox_name: str,
    vmid: int,
    vm_name: str,
    role_name: str,
    ip_address: str,
    note: str,
) -> None:
    sql = text("""
        INSERT INTO server_notes
            (proxmox_name, vmid, vm_name, role_name, ip_address, note)
        VALUES
            (:proxmox_name, :vmid, :vm_name, :role_name, :ip_address, :note)
        ON DUPLICATE KEY UPDATE
            vm_name = VALUES(vm_name),
            role_name = VALUES(role_name),
            ip_address = VALUES(ip_address),
            note = VALUES(note)
    """)
    with engine.begin() as conn:
        conn.execute(
            sql,
            {
                "proxmox_name": proxmox_name,
                "vmid": vmid,
                "vm_name": vm_name,
                "role_name": role_name,
                "ip_address": ip_address,
                "note": note,
            },
        )

def ensure_vm_note_exists(proxmox_name: str, vmid: int, vm_name: str) -> None:
    sql = text("""
        INSERT INTO server_notes
            (proxmox_name, vmid, vm_name, role_name, ip_address, note)
        VALUES
            (:proxmox_name, :vmid, :vm_name, '', '', '')
        ON DUPLICATE KEY UPDATE
            vm_name = VALUES(vm_name)
    """)
    with engine.begin() as conn:
        conn.execute(sql, {
            "proxmox_name": proxmox_name,
            "vmid": vmid,
            "vm_name": vm_name,
        })


def delete_stale_vm_notes(active_keys: set[tuple[str, int]]) -> None:
    sql = text("""
        SELECT proxmox_name, vmid
        FROM server_notes
    """)
    with engine.begin() as conn:
        rows = conn.execute(sql).mappings().all()
        for row in rows:
            key = (row["proxmox_name"], row["vmid"])
            if key not in active_keys:
                conn.execute(
                    text("""
                        DELETE FROM server_notes
                        WHERE proxmox_name = :proxmox_name
                          AND vmid = :vmid
                    """),
                    {
                        "proxmox_name": row["proxmox_name"],
                        "vmid": row["vmid"],
                    }
                )

def find_vm(proxmox_name: str, vmid: int) -> dict[str, Any] | None:
    for vm in merge_vm_and_notes():
        if vm["proxmox_name"] == proxmox_name and int(vm["vmid"]) == int(vmid):
            return vm
    return None

def merge_vm_and_notes() -> list[dict[str, Any]]:
    vms: list[dict[str, Any]] = []
    for pve in PVE_CONFIGS:
        try:
            vms.extend(fetch_qemu_list(pve))
        except Exception as exc:
            vms.append({
                "proxmox_name": pve.get("name", "unknown"),
                "vmid": -1,
                "name": f"API error: {exc}",
                "status": "error",
                "cpus": 0,
                "maxmem": 0,
                "mem": 0,
                "maxdisk": 0,
                "disk": 0,
                "uptime": 0,
            })

    active_keys: set[tuple[str, int]] = set()

    for vm in vms:
        if vm["vmid"] == -1:
            continue
        key = (vm["proxmox_name"], int(vm["vmid"]))
        active_keys.add(key)
        ensure_vm_note_exists(
            proxmox_name=vm["proxmox_name"],
            vmid=int(vm["vmid"]),
            vm_name=vm.get("name", ""),
        )

    delete_stale_vm_notes(active_keys)

    notes_map = load_notes_map()
    for vm in vms:
        meta = notes_map.get((vm["proxmox_name"], vm["vmid"]), {})
        vm["role_name"] = meta.get("role_name", "")
        vm["ip_address"] = meta.get("ip_address", "")
        vm["note"] = meta.get("note", "")

    return sorted(vms, key=lambda x: (x["proxmox_name"], x["vmid"]))


def bytes_to_gb(value: int) -> float:
    return round(value / 1024 / 1024 / 1024, 1) if value else 0.0

def sec_to_text(sec: int) -> str:
    if not sec or sec < 0:
        return "-"
    days = sec // 86400
    hours = (sec % 86400) // 3600
    minutes = (sec % 3600) // 60
    return f"{days}d {hours}h {minutes}m"

def shorten_text(value: str, length: int = 12) -> str:
    if not value:
        return ""
    return value if len(value) <= length else value[:length] + "..."

@app.route("/")
def index():
    vms = merge_vm_and_notes()
    for vm in vms:
        vm["maxmem_gb"] = bytes_to_gb(vm["maxmem"])
        vm["mem_gb"] = bytes_to_gb(vm["mem"])
        vm["maxdisk_gb"] = bytes_to_gb(vm["maxdisk"])
        vm["disk_gb"] = bytes_to_gb(vm["disk"])
        vm["uptime_text"] = sec_to_text(vm["uptime"])
        vm["note_short"] = shorten_text(vm.get("note", ""), 12)
    return render_template("index.html", vms=vms)

@app.route("/api/vms")
def api_vms():
    return jsonify(merge_vm_and_notes())

@app.route("/edit/<proxmox_name>/<int:vmid>", methods=["GET", "POST"])
def edit_vm(proxmox_name: str, vmid: int):
    vm = find_vm(proxmox_name, vmid)
    if not vm:
        flash("対象VMが見つかりませんでした。", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        role_name = (request.form.get("role_name") or "").strip()
        ip_address = (request.form.get("ip_address") or "").strip()
        note = (request.form.get("note") or "").strip()

        upsert_vm_note(
            proxmox_name=proxmox_name,
            vmid=vmid,
            vm_name=vm.get("name", ""),
            role_name=role_name,
            ip_address=ip_address,
            note=note,
        )

        flash(f"{proxmox_name} / {vmid} を更新しました。", "success")
        return redirect(url_for("index"))

    existing = get_vm_note(proxmox_name, vmid) or {}
    vm["role_name"] = existing.get("role_name", vm.get("role_name", ""))
    vm["ip_address"] = existing.get("ip_address", vm.get("ip_address", ""))
    vm["note"] = existing.get("note", vm.get("note", ""))

    return render_template("edit.html", vm=vm)

@app.route("/detail/<proxmox_name>/<int:vmid>")
def detail_vm(proxmox_name: str, vmid: int):
    vm = find_vm(proxmox_name, vmid)
    if not vm:
        flash("対象VMが見つかりませんでした。", "error")
        return redirect(url_for("index"))

    vm["maxmem_gb"] = bytes_to_gb(vm["maxmem"])
    vm["mem_gb"] = bytes_to_gb(vm["mem"])
    vm["maxdisk_gb"] = bytes_to_gb(vm["maxdisk"])
    vm["disk_gb"] = bytes_to_gb(vm["disk"])
    vm["uptime_text"] = sec_to_text(vm["uptime"])

    return render_template("detail.html", vm=vm)
