#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PICK POKER - WEB VULNERABILITY SCANNER
Developer : VIOR77
License   : VIOR77 PERSONAL LICENSE
Version   : 1.0 FULL
Platform  : Windows 10/11, Linux (Kali Linux, Ubuntu, dll), macOS
Bahasa    : Indonesia / English
Runtime   : Python 3

Alat ini HANYA melakukan pemeriksaan pasif/read-only terhadap target yang
diberikan pengguna (HTTP GET/OPTIONS biasa, cek header, cek sertifikat TLS,
DNS lookup). Tidak ada payload injeksi, tidak ada exploitasi aktif, tidak
ada brute force. Gunakan hanya pada domain/aplikasi milik sendiri atau yang
Anda punya izin tertulis untuk mengujinya.

This tool performs PASSIVE / READ-ONLY checks only (plain HTTP GET/OPTIONS,
header inspection, TLS certificate inspection, DNS lookups). No injection
payloads, no active exploitation, no brute force. Use only on targets you
own or are explicitly authorized to test.
"""

import os
import sys
import re
import ssl
import socket
import datetime
from urllib.parse import urlparse

try:
    import requests
except ImportError:
    print("Modul 'requests' belum terpasang. Jalankan: pip install requests")
    print("The 'requests' module is not installed. Run: pip install requests")
    sys.exit(1)

requests.packages.urllib3.disable_warnings()

APP_NAME = "PICK POKER"
DEVELOPER = "VIOR77"
LICENSE = "VIOR77 PERSONAL"
VERSION = "1.0 FULL"

TIMEOUT = 8
USER_AGENT = f"{APP_NAME}-Scanner/{VERSION} (+read-only-audit)"
HEADERS = {"User-Agent": USER_AGENT}

LANG = "id"  # diubah oleh pemilihan bahasa di awal menu


# ----------------------------------------------------------------------
# Dukungan warna lintas platform (Windows CMD/PowerShell, Linux/Kali, macOS)
# ----------------------------------------------------------------------

class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    GREEN = "\033[92m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    MAGENTA = "\033[95m"


def enable_color_support():
    """
    Mengaktifkan dukungan ANSI color di Windows CMD/PowerShell (Windows 10+),
    dan memastikan tetap bekerja normal di Linux/Kali/macOS.
    """
    if os.name == "nt":
        try:
            import colorama
            colorama.init()
        except ImportError:
            try:
                os.system("")  # trik: mengaktifkan ANSI escape di Windows 10+ cmd.exe
            except Exception:
                pass


def c(text, color):
    return f"{color}{text}{C.RESET}"


# ----------------------------------------------------------------------
# Teks dua bahasa (ID / EN)
# ----------------------------------------------------------------------

T = {
    "choose_lang": {
        "id": "Pilih bahasa / Choose language:\n  1. Bahasa Indonesia\n  2. English",
        "en": "Pilih bahasa / Choose language:\n  1. Bahasa Indonesia\n  2. English",
    },
    "choose_lang_prompt": {"id": "Masukkan pilihan (1/2) > ", "en": "Enter choice (1/2) > "},
    "mode_line": {
        "id": "Mode: AUDIT KEAMANAN READ-ONLY ",
        "en": "Mode: READ-ONLY SECURITY AUDIT ",
    },
    "scope_line": {
        "id": "Gunakan hanya pada target milik sendiri / yang berizin.",
        "en": "Use only on targets you own or are authorized to test.",
    },
    "menu_header": {"id": "MENU UTAMA", "en": "MAIN MENU"},
    "menu_1": {"id": "1. Scan target (full audit, 13 modul read-only)", "en": "1. Scan target (full audit, 13 read-only modules)"},
    "menu_2": {"id": "2. Scan banyak target dari file (satu URL per baris)", "en": "2. Scan multiple targets from file (one URL per line)"},
    "menu_3": {"id": "3. Ganti bahasa", "en": "3. Change language"},
    "menu_4": {"id": "4. Keluar", "en": "4. Exit"},
    "menu_prompt": {"id": "Pilih menu > ", "en": "Select menu > "},
    "ask_target": {"id": "Masukkan URL/domain target (mis. domain.com) > ", "en": "Enter target URL/domain (e.g. domain.com) > "},
    "empty_url": {"id": "URL tidak boleh kosong.\n", "en": "URL cannot be empty.\n"},
    "ask_filepath": {"id": "Masukkan path file daftar target (.txt) > ", "en": "Enter path to target list file (.txt) > "},
    "file_fail": {"id": "Gagal membaca file: {e}\n", "en": "Failed to read file: {e}\n"},
    "found_targets": {"id": "Ditemukan {n} target. Mulai scan berurutan...\n", "en": "Found {n} targets. Starting sequential scan...\n"},
    "scan_cancelled": {"id": "\nScan dibatalkan oleh pengguna.\n", "en": "\nScan cancelled by user.\n"},
    "thanks": {"id": "Terima kasih telah menggunakan {app}. Dibuat oleh {dev}.", "en": "Thank you for using {app}. Created by {dev}."},
    "unknown_choice": {"id": "Pilihan tidak dikenal.\n", "en": "Unknown choice.\n"},
    "target_label": {"id": "TARGET", "en": "TARGET"},
    "scan_done": {"id": "SCAN SELESAI", "en": "SCAN COMPLETE"},
    "program_stopped": {"id": "\nProgram dihentikan.", "en": "\nProgram stopped."},
    "none": {"id": "tidak ada", "en": "none"},
    "lvl1": {"id": "BIASA", "en": "NORMAL"},
    "lvl2": {"id": "WASPADA", "en": "CAUTION"},
    "lvl3": {"id": "BAHAYA", "en": "DANGER"},
    "legend_title": {"id": "KETERANGAN LEVEL", "en": "LEVEL LEGEND"},
    "legend_1": {"id": "Level 1 = Biasa    (informasi minor, risiko rendah)", "en": "Level 1 = Normal   (minor info, low risk)"},
    "legend_2": {"id": "Level 2 = Waspada   (konfigurasi lemah, perlu perhatian)", "en": "Level 2 = Caution  (weak configuration, needs attention)"},
    "legend_3": {"id": "Level 3 = Bahaya    (temuan kritis, segera perbaiki)", "en": "Level 3 = Danger   (critical finding, fix immediately)"},
}


def t(key, **kwargs):
    s = T[key][LANG]
    return s.format(**kwargs) if kwargs else s


# ----------------------------------------------------------------------
# Tampilan: banner + kartu As Sekop (ASCII art)
# ----------------------------------------------------------------------

ACE_CARD = r"""
        .------.
        |A .--. |
        | (_/\_)|
        |  __   |
        | /  \  |
        | \  /  |
        |  \/  A|
        `------'
"""


def banner():
    print(c(r"""
 ____  ___ ____ _  __   ____   ___  _  __ _____ ____
|  _ \|_ _/ ___| |/ /  |  _ \ / _ \| |/ /| ____|  _ \
| |_) || | |   | ' /   | |_) | | | | ' / |  _| | |_) |
|  __/ | | |___| . \   |  __/| |_| | . \ | |___|  _ <
|_|  |___\____|_|\_\  |_|    \___/|_|\_\|_____|_| \_\
""", C.RED + C.BOLD))d

    print(c(ACE_CARD, C.WHITE + C.BOLD))

    print(c("              PICK POKER", C.RED + C.BOLD))
    print(c("       WEB VULNERABILITY SCANNER\n", C.RED + C.BOLD))
    print(c(f"       DEVELOPER : {DEVELOPER}", C.CYAN))
    print(c(f"       LICENSE   : {LICENSE}", C.CYAN))
    print(c(f"       VERSION   : {VERSION}", C.CYAN))
    print(c(f"       PLATFORM  : Windows / Linux (Kali, Ubuntu, dll) / macOS\n", C.CYAN))
    print(c(t("mode_line"), C.YELLOW))
    print(c(t("scope_line"), C.YELLOW))
    print()
    print_legend()
    print()


def print_legend():
    print(c(f"[ {t('legend_title')} ]", C.WHITE + C.BOLD))
    print(c(t("legend_1"), C.GREEN))
    print(c(t("legend_2"), C.YELLOW))
    print(c(t("legend_3"), C.RED + C.BOLD))


def line(char="-", n=70, color=C.WHITE):
    print(c(char * n, color))


LEVEL_COLOR = {1: C.YELLOW, 2: C.YELLOW + C.BOLD, 3: C.RED + C.BOLD}
LEVEL_LABEL_KEY = {1: "lvl1", 2: "lvl2", 3: "lvl3"}


def result(tag, msg, level=None):
    """
    tag   : label scan, mis. 'Scan', 'Scan1', dst.
    msg   : deskripsi hasil
    level : None = tidak ada temuan; 1/2/3 = tingkat risiko (Biasa/Waspada/Bahaya)
    """
    if level is None:
        print(c(f"{tag} : {msg} : {t('none')}", C.GREEN))
    else:
        label = t(LEVEL_LABEL_KEY[level])
        color = LEVEL_COLOR.get(level, C.WHITE)
        print(c(f"{tag} : {msg} .. Level {level} [{label}]", color))


# ----------------------------------------------------------------------
# Util
# ----------------------------------------------------------------------

def normalize_url(raw):
    raw = raw.strip()
    if not raw.startswith("http://") and not raw.startswith("https://"):
        raw = "https://" + raw
    return raw


def safe_get(url, allow_redirects=True):
    try:
        return requests.get(
            url, headers=HEADERS, timeout=TIMEOUT,
            verify=False, allow_redirects=allow_redirects
        )
    except requests.exceptions.SSLError:
        return None
    except requests.exceptions.RequestException:
        return None


# ----------------------------------------------------------------------
# 1. HTTP/HTTPS status checker
# ----------------------------------------------------------------------

def scan_status(url, counter):
    tag = f"Scan{counter}" if counter else "Scan"
    resp = safe_get(url)
    if resp is None:
        result(tag, f"{url} : " + ("target tidak dapat diakses" if LANG == "id" else "target unreachable"), level=None)
        return None
    msg = (f"{url} : status HTTP {resp.status_code}, redirect akhir -> {resp.url}" if LANG == "id"
           else f"{url} : HTTP status {resp.status_code}, final redirect -> {resp.url}")
    result(tag, msg, level=None)
    return resp


# ----------------------------------------------------------------------
# 2. Security headers analyzer
# ----------------------------------------------------------------------

SECURITY_HEADERS = {
    "Strict-Transport-Security": 2,
    "Content-Security-Policy": 2,
    "X-Content-Type-Options": 1,
    "X-Frame-Options": 1,
    "Referrer-Policy": 1,
    "Permissions-Policy": 1,
}


def scan_headers(url, resp, counter):
    tag = f"Scan{counter}"
    if resp is None:
        result(tag, f"{url} (security headers)", level=None)
        return
    missing = [(h, lvl) for h, lvl in SECURITY_HEADERS.items() if h not in resp.headers]
    if not missing:
        msg = f"{url}/ : " + ("semua header keamanan standar ditemukan" if LANG == "id" else "all standard security headers present")
        result(tag, msg, level=None)
    else:
        for h, lvl in missing:
            msg = f"{url}/ : header '{h}' " + ("tidak diset" if LANG == "id" else "not set")
            result(tag, msg, level=lvl)


# ----------------------------------------------------------------------
# 3. SSL/TLS certificate checker
# ----------------------------------------------------------------------

def scan_ssl(url, counter):
    tag = f"Scan{counter}"
    parsed = urlparse(url)
    if parsed.scheme != "https":
        msg = f"{url} (SSL/TLS) : " + ("situs tidak menggunakan HTTPS" if LANG == "id" else "site does not use HTTPS")
        result(tag, msg, level=2)
        return
    host = parsed.hostname
    port = parsed.port or 443
    try:
        proto = None
        try:
            ctx0 = ssl.create_default_context()
            ctx0.check_hostname = False
            ctx0.verify_mode = ssl.CERT_NONE
            with socket.create_connection((host, port), timeout=TIMEOUT) as s0:
                with ctx0.wrap_socket(s0, server_hostname=host) as ss0:
                    proto = ss0.version()
        except Exception:
            pass

        try:
            ctx2 = ssl.create_default_context()
            with socket.create_connection((host, port), timeout=TIMEOUT) as sock2:
                with ctx2.wrap_socket(sock2, server_hostname=host) as ssock2:
                    cert2 = ssock2.getpeercert()
                    not_after = cert2.get("notAfter")
                    expire_dt = datetime.datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z")
                    days_left = (expire_dt - datetime.datetime.utcnow()).days
                    if days_left < 0:
                        msg = (f"{host} : sertifikat TLS SUDAH KEDALUWARSA ({not_after})" if LANG == "id"
                               else f"{host} : TLS certificate ALREADY EXPIRED ({not_after})")
                        result(tag, msg, level=3)
                    elif days_left < 15:
                        msg = (f"{host} : sertifikat TLS akan kedaluwarsa dalam {days_left} hari" if LANG == "id"
                               else f"{host} : TLS certificate expiring in {days_left} days")
                        result(tag, msg, level=2)
                    else:
                        msg = (f"{host} : sertifikat TLS valid, berlaku sampai {not_after} ({proto})" if LANG == "id"
                               else f"{host} : TLS certificate valid until {not_after} ({proto})")
                        result(tag, msg, level=None)
        except ssl.SSLCertVerificationError as e:
            msg = (f"{host} : sertifikat TLS tidak valid/self-signed ({e})" if LANG == "id"
                   else f"{host} : invalid/self-signed TLS certificate ({e})")
            result(tag, msg, level=2)
    except Exception as e:
        msg = (f"{host} : gagal memeriksa SSL/TLS ({e})" if LANG == "id" else f"{host} : failed to check SSL/TLS ({e})")
        result(tag, msg, level=None)


# ----------------------------------------------------------------------
# 4. Cookie security analyzer
# ----------------------------------------------------------------------

def scan_cookies(url, resp, counter):
    tag = f"Scan{counter}"
    if resp is None or not resp.cookies:
        result(tag, f"{url} (cookie security)", level=None)
        return
    for cookie in resp.cookies:
        issues = []
        if not cookie.secure:
            issues.append("tanpa flag Secure" if LANG == "id" else "missing Secure flag")
        has_httponly = any(k.lower() == "httponly" for k in getattr(cookie, "_rest", {}))
        if not has_httponly:
            issues.append("tanpa flag HttpOnly" if LANG == "id" else "missing HttpOnly flag")
        samesite = None
        for k, v in getattr(cookie, "_rest", {}).items():
            if k.lower() == "samesite":
                samesite = v
        if not samesite:
            issues.append("tanpa atribut SameSite" if LANG == "id" else "missing SameSite attribute")

        if issues:
            result(tag, f"cookie '{cookie.name}' : {', '.join(issues)}", level=2)
        else:
            msg = f"cookie '{cookie.name}' : " + ("konfigurasi aman" if LANG == "id" else "secure configuration")
            result(tag, msg, level=None)


# ----------------------------------------------------------------------
# 5. Information disclosure detection
# ----------------------------------------------------------------------

INFO_HEADERS = ["Server", "X-Powered-By", "X-AspNet-Version", "X-AspNetMvc-Version"]


def scan_info_disclosure(url, resp, counter):
    tag = f"Scan{counter}"
    if resp is None:
        result(tag, f"{url} (information disclosure)", level=None)
        return
    found = False
    for h in INFO_HEADERS:
        if h in resp.headers:
            msg = (f"header '{h}: {resp.headers[h]}' membocorkan info software/versi" if LANG == "id"
                   else f"header '{h}: {resp.headers[h]}' discloses software/version info")
            result(tag, msg, level=1)
            found = True

    body_sample = resp.text[:3000].lower() if resp.text else ""
    error_markers = [
        "stack trace", "traceback (most recent call last)",
        "fatal error", "warning: mysql_", "ORA-01756",
        "microsoft ole db provider", "syntax error near",
    ]
    for marker in error_markers:
        if marker in body_sample:
            msg = (f"ditemukan pesan error mentah di halaman ('{marker}')" if LANG == "id"
                   else f"raw error message found on page ('{marker}')")
            result(tag, msg, level=2)
            found = True

    if not found:
        msg = f"{url}/ : " + ("tidak ada indikasi information disclosure" if LANG == "id" else "no indication of information disclosure")
        result(tag, msg, level=None)


# ----------------------------------------------------------------------
# 6. Directory listing detection
# ----------------------------------------------------------------------

COMMON_DIRS = ["uploads/", "images/", "files/", "backup/", "assets/", "static/", "data/"]


def scan_directory_listing(url, counter):
    tag = f"Scan{counter}"
    base = url.rstrip("/")
    any_found = False
    for d in COMMON_DIRS:
        target = f"{base}/{d}"
        resp = safe_get(target)
        if resp is not None and resp.status_code == 200:
            body = resp.text.lower()
            if "index of /" in body or "<title>index of" in body:
                msg = f"{target} : " + ("directory listing TERBUKA" if LANG == "id" else "directory listing is OPEN")
                result(tag, msg, level=3)
                any_found = True
    if not any_found:
        msg = f"{base}/ : " + ("tidak ditemukan directory listing terbuka pada path umum" if LANG == "id"
                                else "no open directory listing found on common paths")
        result(tag, msg, level=None)


# ----------------------------------------------------------------------
# 7. Exposed configuration/file checks (GET terbatas)
# ----------------------------------------------------------------------

EXPOSED_PATHS = [
    (".env", 3), (".git/config", 3), ("config.php.bak", 3), ("wp-config.php.bak", 3),
    ("backup.zip", 2), ("backup.sql", 3), (".htpasswd", 3),
    ("phpinfo.php", 2), ("server-status", 2), ("robots.txt", None),
]


def scan_exposed_files(url, counter):
    tag = f"Scan{counter}"
    base = url.rstrip("/")
    any_found = False
    for path, lvl in EXPOSED_PATHS:
        target = f"{base}/{path}"
        resp = safe_get(target, allow_redirects=False)
        if resp is not None and resp.status_code == 200 and len(resp.content) > 0:
            if path == "robots.txt":
                msg = f"{target} : " + ("file publik ditemukan (informasi saja)" if LANG == "id" else "public file found (informational)")
                result(tag, msg, level=None)
                continue
            msg = f"{target} : " + ("file sensitif KEMUNGKINAN TER-EXPOSE (HTTP 200)" if LANG == "id"
                                     else "sensitive file POSSIBLY EXPOSED (HTTP 200)")
            result(tag, msg, level=lvl)
            any_found = True
    if not any_found:
        msg = f"{base}/ : " + ("tidak ditemukan file konfigurasi/sensitif yang ter-expose" if LANG == "id"
                                else "no exposed configuration/sensitive files found")
        result(tag, msg, level=None)


# ----------------------------------------------------------------------
# 8. HTTP methods / verb tampering checker (OPTIONS request, read-only)
# ----------------------------------------------------------------------

RISKY_METHODS = {"PUT": 2, "DELETE": 2, "TRACE": 2, "CONNECT": 1}


def scan_http_methods(url, counter):
    tag = f"Scan{counter}"
    try:
        resp = requests.options(url, headers=HEADERS, timeout=TIMEOUT, verify=False)
    except requests.exceptions.RequestException:
        result(tag, f"{url} (HTTP methods)", level=None)
        return
    allow = resp.headers.get("Allow", "")
    if not allow:
        msg = f"{url} : " + ("header 'Allow' tidak dikembalikan oleh OPTIONS" if LANG == "id"
                              else "'Allow' header not returned by OPTIONS")
        result(tag, msg, level=None)
        return
    methods = [m.strip().upper() for m in allow.split(",")]
    found_risky = False
    for m in methods:
        if m in RISKY_METHODS:
            msg = (f"{url} : method '{m}' diizinkan server (Allow: {allow})" if LANG == "id"
                   else f"{url} : method '{m}' allowed by server (Allow: {allow})")
            result(tag, msg, level=RISKY_METHODS[m])
            found_risky = True
    if not found_risky:
        msg = (f"{url} : method yang diizinkan wajar (Allow: {allow})" if LANG == "id"
               else f"{url} : allowed methods look normal (Allow: {allow})")
        result(tag, msg, level=None)


# ----------------------------------------------------------------------
# 9. CORS misconfiguration checker (passive Origin reflection test)
# ----------------------------------------------------------------------

def scan_cors(url, counter):
    tag = f"Scan{counter}"
    probe_origin = "https://pickpoker-cors-probe.invalid"
    try:
        resp = requests.get(url, headers={**HEADERS, "Origin": probe_origin}, timeout=TIMEOUT, verify=False)
    except requests.exceptions.RequestException:
        result(tag, f"{url} (CORS)", level=None)
        return
    acao = resp.headers.get("Access-Control-Allow-Origin")
    acac = resp.headers.get("Access-Control-Allow-Credentials", "").lower()

    if acao == "*":
        if acac == "true":
            msg = (f"{url} : CORS Allow-Origin '*' DIKOMBINASIKAN dengan Allow-Credentials true (tidak valid/berbahaya)" if LANG == "id"
                   else f"{url} : CORS Allow-Origin '*' COMBINED with Allow-Credentials true (invalid/dangerous)")
            result(tag, msg, level=3)
        else:
            msg = (f"{url} : CORS Allow-Origin diset ke wildcard '*'" if LANG == "id"
                   else f"{url} : CORS Allow-Origin set to wildcard '*'")
            result(tag, msg, level=1)
    elif acao == probe_origin:
        lvl = 3 if acac == "true" else 2
        extra = " + credentials=true" if acac == "true" else ""
        msg = (f"{url} : server MEREFLEKSIKAN origin asing apa pun ke Access-Control-Allow-Origin{extra}" if LANG == "id"
               else f"{url} : server REFLECTS any arbitrary origin into Access-Control-Allow-Origin{extra}")
        result(tag, msg, level=lvl)
    elif acao:
        msg = (f"{url} : CORS Allow-Origin diset ke '{acao}' (origin tertentu)" if LANG == "id"
               else f"{url} : CORS Allow-Origin set to '{acao}' (specific origin)")
        result(tag, msg, level=None)
    else:
        msg = f"{url} : " + ("tidak ada header CORS pada respons" if LANG == "id" else "no CORS header on response")
        result(tag, msg, level=None)


# ----------------------------------------------------------------------
# 10. security.txt / sitemap / well-known checker
# ----------------------------------------------------------------------

WELLKNOWN_PATHS = [".well-known/security.txt", "security.txt", "sitemap.xml", "crossdomain.xml", "clientaccesspolicy.xml"]


def scan_wellknown(url, counter):
    tag = f"Scan{counter}"
    base = url.rstrip("/")
    any_found = False
    for path in WELLKNOWN_PATHS:
        target = f"{base}/{path}"
        resp = safe_get(target, allow_redirects=False)
        if resp is not None and resp.status_code == 200 and len(resp.content) > 0:
            msg = f"{target} : " + ("file ditemukan (informasi saja)" if LANG == "id" else "file found (informational)")
            result(tag, msg, level=None)
            any_found = True
    if not any_found:
        msg = f"{base}/ : " + ("tidak ada file security.txt/sitemap pada path standar" if LANG == "id"
                                else "no security.txt/sitemap file on standard paths")
        result(tag, msg, level=None)


# ----------------------------------------------------------------------
# 11. Exposed API docs / debug endpoints (GET terbatas, read-only)
# ----------------------------------------------------------------------

API_DEBUG_PATHS = [
    ("swagger.json", 2), ("swagger-ui.html", 1), ("api-docs", 1),
    ("actuator/health", 1), ("actuator/env", 3), ("debug", 1),
    ("_profiler", 2), ("graphql", 1), ("admin/", 1),
]


def scan_api_debug(url, counter):
    tag = f"Scan{counter}"
    base = url.rstrip("/")
    any_found = False
    for path, lvl in API_DEBUG_PATHS:
        target = f"{base}/{path}"
        resp = safe_get(target, allow_redirects=False)
        if resp is not None and resp.status_code == 200 and len(resp.content) > 0:
            msg = f"{target} : " + ("endpoint API/debug KEMUNGKINAN TERBUKA (HTTP 200)" if LANG == "id"
                                     else "API/debug endpoint POSSIBLY EXPOSED (HTTP 200)")
            result(tag, msg, level=lvl)
            any_found = True
    if not any_found:
        msg = f"{base}/ : " + ("tidak ditemukan endpoint API/debug yang terbuka pada path umum" if LANG == "id"
                                else "no exposed API/debug endpoints found on common paths")
        result(tag, msg, level=None)


# ----------------------------------------------------------------------
# 12. Mixed content & form security checker (analisis HTML respons)
# ----------------------------------------------------------------------

def scan_mixed_content(url, resp, counter):
    tag = f"Scan{counter}"
    if resp is None or not resp.text:
        result(tag, f"{url} (mixed content / form)", level=None)
        return
    body = resp.text
    is_https = url.startswith("https://")
    found = False

    if is_https:
        http_refs = re.findall(r'(?:src|href)=["\']http://[^"\']+["\']', body, re.IGNORECASE)
        if http_refs:
            msg = (f"{url} : ditemukan {len(http_refs)} referensi resource http:// di halaman HTTPS (mixed content)" if LANG == "id"
                   else f"{url} : found {len(http_refs)} http:// resource references on an HTTPS page (mixed content)")
            result(tag, msg, level=2)
            found = True

    password_forms = re.findall(r'<input[^>]*type=["\']password["\'][^>]*>', body, re.IGNORECASE)
    for pf in password_forms:
        if 'autocomplete="off"' not in pf.lower():
            msg = (f"{url} : form password tanpa autocomplete='off' terdeteksi" if LANG == "id"
                   else f"{url} : password form without autocomplete='off' detected")
            result(tag, msg, level=1)
            found = True
            break

    if not found:
        msg = f"{url} : " + ("tidak ada indikasi mixed content / form password bermasalah" if LANG == "id"
                              else "no indication of mixed content / problematic password form")
        result(tag, msg, level=None)


# ----------------------------------------------------------------------
# 13. DNS & mail security checker (SPF/DMARC, read-only DNS lookup)
# ----------------------------------------------------------------------

def scan_dns_security(url, counter):
    tag = f"Scan{counter}"
    host = urlparse(url).hostname
    try:
        answers = socket.getaddrinfo(host, None)
        if answers:
            ips = sorted(set(a[4][0] for a in answers))
            shown = ", ".join(ips[:3]) + ("..." if len(ips) > 3 else "")
            msg = (f"{host} : domain teresolusi ke {len(ips)} alamat IP ({shown})" if LANG == "id"
                   else f"{host} : domain resolves to {len(ips)} IP address(es) ({shown})")
            result(tag, msg, level=None)
    except socket.gaierror:
        msg = f"{host} : " + ("domain tidak dapat diresolusi" if LANG == "id" else "domain could not be resolved")
        result(tag, msg, level=None)
        return

    try:
        import dns.resolver
    except ImportError:
        msg = f"{host} : " + ("cek SPF/DMARC dilewati (pasang 'dnspython': pip install dnspython)" if LANG == "id"
                               else "SPF/DMARC check skipped (install 'dnspython': pip install dnspython)")
        result(tag, msg, level=None)
        return

    def has_txt(name, marker):
        try:
            records = dns.resolver.resolve(name, "TXT", lifetime=TIMEOUT)
            for r in records:
                txt = b"".join(r.strings).decode(errors="ignore") if hasattr(r, "strings") else str(r)
                if marker in txt.lower():
                    return True
        except Exception:
            return False
        return False

    if has_txt(host, "v=spf1"):
        msg = f"{host} : " + ("record SPF ditemukan" if LANG == "id" else "SPF record found")
        result(tag, msg, level=None)
    else:
        msg = f"{host} : " + ("record SPF TIDAK ditemukan (rawan email spoofing)" if LANG == "id"
                               else "SPF record NOT found (prone to email spoofing)")
        result(tag, msg, level=2)

    if has_txt(f"_dmarc.{host}", "v=dmarc1"):
        msg = f"{host} : " + ("record DMARC ditemukan" if LANG == "id" else "DMARC record found")
        result(tag, msg, level=None)
    else:
        msg = f"{host} : " + ("record DMARC TIDAK ditemukan (rawan email spoofing)" if LANG == "id"
                               else "DMARC record NOT found (prone to email spoofing)")
        result(tag, msg, level=2)


# ----------------------------------------------------------------------
# Runner utama
# ----------------------------------------------------------------------

def run_full_scan(raw_url):
    url = normalize_url(raw_url)
    print()
    line("=", color=C.RED + C.BOLD)
    print(c(f" {t('target_label')} : {url}", C.WHITE + C.BOLD))
    line("=", color=C.RED + C.BOLD)

    counter = 0
    counter += 1; resp = scan_status(url, counter)
    counter += 1; scan_headers(url, resp, counter)
    counter += 1; scan_ssl(url, counter)
    counter += 1; scan_cookies(url, resp, counter)
    counter += 1; scan_info_disclosure(url, resp, counter)
    counter += 1; scan_directory_listing(url, counter)
    counter += 1; scan_exposed_files(url, counter)
    counter += 1; scan_http_methods(url, counter)
    counter += 1; scan_cors(url, counter)
    counter += 1; scan_wellknown(url, counter)
    counter += 1; scan_api_debug(url, counter)
    counter += 1; scan_mixed_content(url, resp, counter)
    counter += 1; scan_dns_security(url, counter)

    line("=", color=C.RED + C.BOLD)
    print(c(f" {t('scan_done')}", C.GREEN + C.BOLD))
    line("=", color=C.RED + C.BOLD)
    print()


def choose_language():
    global LANG
    print(c(T["choose_lang"]["id"], C.CYAN))
    choice = input(c(T["choose_lang_prompt"]["id"], C.WHITE)).strip()
    LANG = "en" if choice == "2" else "id"


def main_menu():
    enable_color_support()
    choose_language()
    banner()
    while True:
        line(color=C.WHITE)
        print(c(f"[ {t('menu_header')} ]", C.MAGENTA + C.BOLD))
        print(c(t("menu_1"), C.WHITE))
        print(c(t("menu_2"), C.WHITE))
        print(c(t("menu_3"), C.WHITE))
        print(c(t("menu_4"), C.WHITE))
        line(color=C.WHITE)
        choice = input(c(t("menu_prompt"), C.CYAN)).strip()

        if choice == "1":
            target = input(c(t("ask_target"), C.CYAN)).strip()
            if not target:
                print(c(t("empty_url"), C.RED))
                continue
            try:
                run_full_scan(target)
            except KeyboardInterrupt:
                print(c(t("scan_cancelled"), C.YELLOW))

        elif choice == "2":
            path = input(c(t("ask_filepath"), C.CYAN)).strip()
            try:
                with open(path, "r", encoding="utf-8") as f:
                    targets = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
            except OSError as e:
                print(c(t("file_fail", e=e), C.RED))
                continue
            print(c(t("found_targets", n=len(targets)), C.CYAN))
            for target in targets:
                try:
                    run_full_scan(target)
                except KeyboardInterrupt:
                    print(c(t("scan_cancelled"), C.YELLOW))
                    break

        elif choice == "3":
            choose_language()
            banner()

        elif choice == "4":
            print(c("\n" + t("thanks", app=APP_NAME, dev=DEVELOPER), C.RED + C.BOLD))
            break

        else:
            print(c(t("unknown_choice"), C.RED))


if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        print(c(t("program_stopped"), C.YELLOW))
        sys.exit(0)
