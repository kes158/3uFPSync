#!/usr/bin/env python3
"""Run AirFair registration/auth sync and install LocalDevVPN.

The 3uTools flow was reconstructed from libidm.1.0.0.dylib. The default aid
provider uses the alternate JSON endpoints documented by 3uFPSync-iOS.
Both providers share the device-side steps:
  1. Request host Grappa from the selected provider
  2. ATC RequestingSync (nested HostInfo, dataclasses) -> ReadyForSync (DeviceInfo.Grappa)
  3. Read /AirFair/sync/afsync.rq + .sig via AFC
  4. Request afsync.rs and its signature from the selected provider
  5. Write /AirFair/sync/afsync.rs + .sig via AFC
  6. ATC FinishedSyncingMetadata
  7. Install apps/LocalDevVPN_1.3.0.c1f2.ipa if LocalDevVPN is not already installed
"""
import argparse
import asyncio
import base64
import binascii
import os
import plistlib
import struct
import sys
import time
from pathlib import Path

try:
    import requests
    from pymobiledevice3.lockdown import create_using_usbmux
    from pymobiledevice3.services.afc import AfcService
    from pymobiledevice3.services.installation_proxy import InstallationProxyService
except ModuleNotFoundError as exc:
    reqs = Path(__file__).resolve().parent / "requirements.txt"
    raise SystemExit(
        f"Missing dependency: {exc.name or 'required package'}\n"
        f"Install requirements with: python3 -m pip install -r {reqs}"
    ) from exc

URL = "https://a2-s.3u.com?pc_vs=9.01.010"
AID_URL = "http://aid.aidserv.cn/AppleRemoteAuth.aid"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
MAGIC = 0x35467891
LOCALDEV_VPN_BUNDLE_ID = "com.jkcoxson.LocalDevVPN"
LOCALDEV_VPN_IPA = Path(__file__).resolve().parent / "apps" / "LocalDevVPN_1.3.0.c1f2.ipa"


def normalize_udid(value: str) -> str:
    value = value.strip()
    if "-" not in value and len(value) == 24:
        value = f"{value[:8]}-{value[8:]}"
    return value


async def resolve_udid(value: str | None) -> str:
    if value:
        udid = normalize_udid(value)
        print(f"Using UDID: {udid}")
        return udid
    from pymobiledevice3 import usbmux

    devices = await usbmux.list_devices()
    if not devices:
        raise RuntimeError("No connected device found; pass a UDID explicitly.")
    unique_devices = {}
    for device in devices:
        # The same iPhone may appear over both USB and Wi-Fi. Show it once.
        if device.serial not in unique_devices or str(getattr(device, "connection_type", "")).lower() == "usb":
            unique_devices[device.serial] = device
    choices = list(unique_devices.values())
    if len(choices) == 1:
        print(f"Using device: {choices[0].serial}")
        return choices[0].serial

    print("Connected devices:")
    for number, device in enumerate(choices, start=1):
        try:
            device_lockdown = await create_using_usbmux(serial=device.serial)
            name = await device_lockdown.get_value(key="DeviceName")
        except Exception:
            name = "Name unavailable"
        connection = str(getattr(device, "connection_type", "")).lower()
        connection_label = "Wi-Fi" if connection == "network" else connection.upper()
        print(f"  {number}. {name} ({device.serial}, {connection_label})")

    while True:
        try:
            choice = input(f"Select device [1-{len(choices)}]: ").strip()
        except EOFError as exc:
            raise RuntimeError("Device selection requires terminal input; pass a UDID explicitly.") from exc
        if choice.isdecimal() and 1 <= int(choice) <= len(choices):
            selected = choices[int(choice) - 1]
            print(f"Using device: {selected.serial}")
            return selected.serial
        print("Enter a number from the list.")


async def ensure_app_installed(lockdown, bundle_id: str, ipa: Path) -> None:
    ipa = Path(ipa)
    async with InstallationProxyService(lockdown=lockdown) as proxy:
        apps = await proxy.get_apps(
            application_type="Any",
            bundle_identifiers=[bundle_id],
        )
        if bundle_id in apps:
            print(f"{bundle_id} already installed; skipping install.")
            return
        if not ipa.is_file():
            raise FileNotFoundError(f"IPA not found for {bundle_id}: {ipa}")
        print(f"{bundle_id} not installed; installing {ipa}...")
        await proxy.install_from_local(ipa)
        print(f"Installed {bundle_id}.")


def crc16(data: bytes) -> int:
    return binascii.crc_hqx(data, 0) & 0xFFFF


def save(name: str, data: bytes) -> None:
    path = os.path.join("artifacts", name)
    with open(path, "wb") as f:
        f.write(data)
    print(f"saved {path} ({len(data)} bytes)")


def make_pack(region: bytes, kind: int) -> bytes:
    """12-byte header + region; CRC16 covers region; header[8:12] = len(region)."""
    crc = crc16(region)
    header = struct.pack("<IHHI", MAGIC, kind, crc, len(region))
    return header + region


def parse_pack(data: bytes) -> tuple[int, int, bytes]:
    if len(data) < 12:
        raise ValueError(f"pack too short: {len(data)}")
    magic, kind, crc, length = struct.unpack_from("<IHHI", data, 0)
    if magic != MAGIC:
        raise ValueError(f"bad magic {magic:#x}")
    if len(data) < 12 + length:
        raise ValueError(f"truncated pack: header len {length}, have {len(data)-12}")
    region = data[12:12 + length]
    calc = crc16(region)
    if calc != crc:
        print(f"WARN crc mismatch header={crc:#x} calc={calc:#x}")
    return kind, crc, region


def http_post(session: requests.Session, region: bytes, kind: int, label: str) -> bytes:
    body = make_pack(region, kind)
    save(f"{label}_request.bin", body)
    r = session.post(
        URL,
        data=body,
        headers={
            "Expect": "",
            "User-Agent": USER_AGENT,
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "*/*",
        },
        timeout=15,
    )
    print(f"{label}: HTTP {r.status_code} len={len(r.content)} cookies={session.cookies.get_dict()}")
    save(f"{label}_response.bin", r.content)
    r.raise_for_status()
    return r.content


def step2(session: requests.Session, udid: str) -> tuple[int, bytes]:
    # libidm get_step_2_data: payload is u32 ascii_length + 24-char ASCII UDID
    udid_ascii = udid.replace("-", "").encode("ascii")
    region = struct.pack("<I", len(udid_ascii)) + udid_ascii
    data = http_post(session, region, 0x64D2, "step2")
    if len(data) < 12 or data[:4] != struct.pack("<I", MAGIC):
        raise RuntimeError(f"bad step2 response: {data.hex()}")
    if data[4] == 0xC9:
        raise RuntimeError(f"step2 error code {data[5]:#x}: {data.hex()}")
    kind, _, payload = parse_pack(data)
    print(f"step2 response kind={kind:#x} region={len(payload)}")
    if kind == 0x64CB:
        value = struct.unpack_from("<I", payload, 0)[0]
        grappa_len = struct.unpack_from("<I", payload, 4)[0]
        grappa = payload[8:8 + grappa_len]
        print(f"step2 value={value:#x} grappa={len(grappa)} {grappa[:16].hex()} trailing={len(payload)-8-grappa_len}")
        return value, grappa
    raise RuntimeError(f"unexpected step2 kind {kind:#x} region={payload.hex()}")


def aid_post(session: requests.Session, path: str, payload: dict) -> dict:
    response = session.post(
        f"{AID_URL}/{path}", json=payload,
        headers={"Accept": "application/json", "User-Agent": "3uFPSync-PC"},
        timeout=15,
    )
    print(f"aid {path}: HTTP {response.status_code}")
    response.raise_for_status()
    result = response.json()
    if not isinstance(result, dict) or result.get("ret") not in (True, 1):
        message = result.get("msg", result.get("message", "invalid response")) if isinstance(result, dict) else "invalid response"
        raise RuntimeError(f"aid {path} failed: {message}")
    return result


def aid_grappa(session: requests.Session, udid: str) -> tuple[int, bytes]:
    result = aid_post(session, "GenerateGrappa", {"udid": udid})
    session_id = result.get("grappa_session_id")
    if not isinstance(session_id, int) or session_id < 0:
        raise RuntimeError("aid GenerateGrappa returned an invalid session ID")
    grappa = base64.b64decode(result["grappaData"], validate=True)
    if not grappa:
        raise RuntimeError("aid GenerateGrappa returned empty Grappa data")
    return session_id, grappa


def aid_rs(session: requests.Session, udid: str, session_id: int, dsid: int,
           device_type: int, key_type_support: int, cert: bytes,
           ready_grappa: bytes, rq: bytes, rq_sig: bytes) -> tuple[bytes, bytes]:
    result = aid_post(session, "GenerateRS", {
        "rq_data": base64.b64encode(rq).decode("ascii"),
        "rq_sig_data": base64.b64encode(rq_sig).decode("ascii"),
        "grappa_session_id": session_id,
        "fair_play_certificate": base64.b64encode(cert).decode("ascii"),
        "fair_device_type": device_type,
        "KeyTypeSupportVersion": key_type_support,
        "fair_play_guid": udid,
        "grappa": base64.b64encode(ready_grappa).decode("ascii"),
        "dsid": dsid,
    })
    rs = base64.b64decode(result["rs_data"], validate=True)
    rs_sig = base64.b64decode(result["rs_sig_data"], validate=True)
    if not rs or not rs_sig:
        raise RuntimeError("aid GenerateRS returned empty response data")
    return rs, rs_sig


async def recv_plist(service, label: str, timeout: float = 5.0):
    try:
        reply = await asyncio.wait_for(service.recv_plist(endianity="<"), timeout)
        command = reply.get("Command") if isinstance(reply, dict) else type(reply).__name__
        print(f"{label}: {command} id={reply.get('Id') if isinstance(reply, dict) else ''} session={reply.get('Session') if isinstance(reply, dict) else ''}")
        return reply
    except asyncio.TimeoutError:
        print(f"{label}: <idle>")
        return None


async def atc_requesting_sync(lockdown, grappa: bytes):
    service = await lockdown.start_lockdown_service("com.apple.atc")
    for i in range(10):
        reply = await recv_plist(service, f"atc startup[{i}]")
        if reply is None:
            break
        if reply.get("Command") == "SyncAllowed":
            break
    request = {
        "Command": "RequestingSync",
        "Session": 1,
        "Params": {
            "HostInfo": {
                "SyncHostName": "pc",
                "SyncedDataclasses": [],
                "Version": "12.6.0.100",
                "Grappa": bytes(grappa),
                "LibraryID": "5AC547BA5322B210",
            },
            "Dataclasses": ["Keybag"],
            "DataclassAnchors": {},
        },
    }
    save("requesting_sync.plist", plistlib.dumps(request, fmt=plistlib.FMT_BINARY))
    await service.send_plist(request, endianity="<", fmt=plistlib.FMT_BINARY)
    print("sent RequestingSync")
    ready = None
    for i in range(12):
        reply = await recv_plist(service, f"atc after_requesting_sync[{i}]", timeout=5.0)
        if reply is None:
            break
        command = reply.get("Command")
        if command == "ReadyForSync":
            ready = reply
            break
        if command in ("SyncFailed", "SyncFinished"):
            raise RuntimeError(f"ATC {command}: {reply}")
    if ready is None:
        raise RuntimeError("no ReadyForSync reply")
    info = ready.get("Params", {}).get("DeviceInfo", {})
    ready_grappa = info.get("Grappa")
    print("ReadyForSync DataclassAnchors:", ready.get("Params", {}).get("DataclassAnchors"))
    print("ReadyForSync DeviceInfo keys:", list(info))
    if not isinstance(ready_grappa, bytes):
        raise RuntimeError(f"no DeviceInfo.Grappa in ReadyForSync: {ready}")
    print(f"ready grappa={len(ready_grappa)} {ready_grappa[:16].hex()}")
    return service, ready_grappa


def build_step3_region(device_type: int, key_type_support: int, step2_value: int,
                       udid_hex: str, cert: bytes, ready_grappa: bytes,
                       rq: bytes, rq_sig: bytes) -> bytes:
    udid_bytes = bytes.fromhex(udid_hex)
    parts = [
        struct.pack("<IIII", device_type, key_type_support, step2_value, len(udid_bytes)),
        udid_bytes,
        struct.pack("<I", len(cert)), cert,
        struct.pack("<I", len(ready_grappa)), ready_grappa,
        struct.pack("<I", len(rq)), rq,
        struct.pack("<I", len(rq_sig)), rq_sig,
    ]
    return b"".join(parts)


def parse_step3_response(data: bytes) -> tuple[int, dict]:
    if len(data) >= 6 and data[:4] == struct.pack("<I", MAGIC) and data[4] == 0xC9:
        print(f"step3 error code {data[5]:#x}: {data.hex()}")
        return 0xC9, {"code": data[5], "raw": data}
    kind, _, region = parse_pack(data)
    print(f"step3 response kind={kind:#x} byte4={data[4]:#x} region={len(region)}")
    if kind == 0x64CD:
        pos = 0
        rs_len = struct.unpack_from("<I", region, pos)[0]; pos += 4
        rs = region[pos:pos + rs_len]; pos += rs_len
        sig_len = struct.unpack_from("<I", region, pos)[0]; pos += 4
        rs_sig = region[pos:pos + sig_len]; pos += sig_len
        num_len = struct.unpack_from("<I", region, pos)[0]; pos += 4
        numbers = region[pos:pos + num_len]; pos += num_len
        print(f"step3 rs={len(rs)} rs.sig={len(rs_sig)} numbers_len={num_len} trailing={len(region)-pos}")
        return kind, {"rs": rs, "rs_sig": rs_sig, "numbers": numbers}
    if kind == 0x64CF:
        # error string: length at region[0:4], bytes after
        if len(region) >= 4:
            n = struct.unpack_from("<i", region, 0)[0]
            message = region[4:4 + n]
        else:
            message = region
        return kind, {"message": message}
    if kind == 0x64C9:
        return kind, {"code": region[1] if len(region) > 1 else None, "region": region}
    return kind, {"region": region}


async def main() -> int:
    parser = argparse.ArgumentParser(description="Run the 3uTools AirFair registration/auth sync flow.")
    parser.add_argument("udid", nargs="?", help="device UDID (optional; defaults to first connected device)")
    parser.add_argument("--provider", choices=("aid", "threeu"), default="aid",
                        help="authorization server (default: aid)")
    parser.add_argument("--aid-dsid", type=int, default=0,
                        help="aid account ID (default: 0, server default)")
    args = parser.parse_args()
    if args.aid_dsid < 0:
        parser.error("--aid-dsid must be nonnegative")
    started = time.time()
    udid = await resolve_udid(args.udid)
    lockdown = await create_using_usbmux(serial=udid)
    os.makedirs("artifacts", exist_ok=True)
    http = requests.Session()
    if args.provider == "aid":
        session_id, grappa = aid_grappa(http, udid)
    else:
        value, grappa = step2(http, udid)

    service = None
    try:
        service, ready_grappa = await atc_requesting_sync(lockdown, grappa)

        async with AfcService(lockdown) as afc:
            rq_path = "/AirFair/sync/afsync.rq"
            rq_sig_path = "/AirFair/sync/afsync.rq.sig"
            rq = await afc.get_file_contents(rq_path)
            rq_sig = await afc.get_file_contents(rq_sig_path)
            print(f"AFC read afsync.rq={len(rq)} afsync.rq.sig={len(rq_sig)}")
            save("afsync.rq", rq)
            save("afsync.rq.sig", rq_sig)

            fp = await lockdown.get_value(domain="com.apple.mobile.iTunes")
            device_type = fp["FairPlayDeviceType"]
            key_type_support = fp["KeyTypeSupportVersion"]
            cert = fp["FairPlayCertificate"]
            print(f"FairPlayDeviceType={device_type} KeyTypeSupportVersion={key_type_support} cert={len(cert)}")

            if args.provider == "aid":
                rs, rs_sig = aid_rs(http, udid, session_id, args.aid_dsid,
                                    device_type, key_type_support, cert,
                                    ready_grappa, rq, rq_sig)
                numbers = b""
            else:
                region = build_step3_region(device_type, key_type_support, value, udid.replace("-", ""), cert, ready_grappa, rq, rq_sig)
                print(f"step3 region len={len(region)}")
                resp = http_post(http, region, 0x64CC, "step3")
                kind, parsed = parse_step3_response(resp)
                if kind != 0x64CD:
                    print("step3 FAILED:", {k: (v.hex() if isinstance(v, bytes) else v) for k, v in parsed.items()})
                    return 2
                rs = parsed["rs"]
                rs_sig = parsed["rs_sig"]
                numbers = parsed["numbers"]
            save("afsync.rs", rs)
            save("afsync.rs.sig", rs_sig)
            save("numbers.bin", numbers)
            print("numbers:", numbers.decode("utf-8", "replace"))

            await afc.set_file_contents("/AirFair/sync/afsync.rs", rs)
            await afc.set_file_contents("/AirFair/sync/afsync.rs.sig", rs_sig)
            print("AFC wrote afsync.rs + afsync.rs.sig")
            print("AFC dir now:", await afc.listdir("/AirFair/sync"))

        finish = {
            "Command": "FinishedSyncingMetadata",
            "Session": 1,
            "Params": {
                "SyncTypes": {"VoiceMemo": 1, "Ringtone": 1, "Media": 1},
                "DataclassAnchors": {"Data": "0", "Book": "0", "Media": "0"},
            },
        }
        save("finished_syncing_metadata.plist", plistlib.dumps(finish, fmt=plistlib.FMT_BINARY))
        await service.send_plist(finish, endianity="<", fmt=plistlib.FMT_BINARY)
        print("sent FinishedSyncingMetadata")
        for i in range(5):
            reply = await recv_plist(service, f"atc after_finished[{i}]", timeout=3.0)
            if reply is None:
                break
            print("  full:", reply)
        print(f"DONE in {time.time() - started:.2f}s")
    finally:
        if service is not None:
            await service.close()
    await ensure_app_installed(lockdown, LOCALDEV_VPN_BUNDLE_ID, LOCALDEV_VPN_IPA)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
