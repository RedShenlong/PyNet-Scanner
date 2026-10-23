#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ==============================================================================
#  RedShenlong :: PyNet Scanner  ·  v2.0 "DRAGONFIRE"
#  Escaner de red de alto rendimiento con deteccion de servicio, version y
#  vulnerabilidades. Motor grafico de terminal truecolor construido a mano.
#
#  Zero dependencias externas - solo biblioteca estandar de Python 3.8+
#  https://redshenlong.com
#
#  USO AUTORIZADO UNICAMENTE. Ver DISCLAIMER en README.md.
# ==============================================================================

import socket
import ssl
import sys
import os
import re
import json
import time
import threading
import subprocess
import shutil
import ipaddress
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# ==============================================================================
#  TEMA / PALETA  ·  marca RedShenlong (rojo dragon)
# ==============================================================================

class C:
    """Paleta truecolor de la marca RedShenlong."""
    RED        = (225, 29, 39)     # rojo primario  #E11D27
    CRIMSON    = (255, 45, 55)     # rojo brillante
    EMBER      = (255, 110, 60)    # brasa / naranja
    BLOOD      = (120, 10, 16)     # rojo oscuro
    DEEP       = (70, 4, 8)        # rojo profundo (fondos)
    GOLD       = (255, 196, 70)    # acento dorado
    WHITE      = (238, 238, 238)
    BONE       = (205, 200, 200)
    GRAY       = (120, 120, 125)
    DIM        = (80, 80, 85)
    OK         = (40, 210, 130)    # verde seguro
    WARN       = (245, 180, 45)    # ambar
    CRIT       = (255, 60, 70)     # critico
    CYANACC    = (90, 200, 220)    # acento info
    BLACK      = (12, 10, 11)


# -- soporte de color: solo si es TTY y no se pide NO_COLOR ---------------------
_USE_COLOR = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None \
    and os.environ.get("TERM", "") != "dumb"

ESC = "\x1b["


def fg(rgb):
    if not _USE_COLOR:
        return ""
    r, g, b = rgb
    return f"{ESC}38;2;{r};{g};{b}m"


def bg(rgb):
    if not _USE_COLOR:
        return ""
    r, g, b = rgb
    return f"{ESC}48;2;{r};{g};{b}m"


RESET = f"{ESC}0m" if _USE_COLOR else ""
BOLD  = f"{ESC}1m" if _USE_COLOR else ""
DIMA  = f"{ESC}2m" if _USE_COLOR else ""
ITAL  = f"{ESC}3m" if _USE_COLOR else ""
UNDER = f"{ESC}4m" if _USE_COLOR else ""


def paint(text, rgb, bold=False):
    if not _USE_COLOR:
        return text
    return f"{BOLD if bold else ''}{fg(rgb)}{text}{RESET}"


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(text, start, end, bold=True):
    """Pinta un string con un degradado horizontal entre dos colores."""
    if not _USE_COLOR:
        return text
    n = max(len(text) - 1, 1)
    out = []
    for i, ch in enumerate(text):
        out.append(fg(lerp(start, end, i / n)) + ch)
    return (BOLD if bold else "") + "".join(out) + RESET


# ==============================================================================
#  PRIMITIVAS DE TERMINAL
# ==============================================================================

def term_width(default=92):
    try:
        return min(shutil.get_terminal_size().columns, 120)
    except Exception:
        return default


def hide_cursor():
    if _USE_COLOR:
        sys.stdout.write(f"{ESC}?25l")


def show_cursor():
    if _USE_COLOR:
        sys.stdout.write(f"{ESC}?25h")


def clear():
    if _USE_COLOR:
        sys.stdout.write(f"{ESC}2J{ESC}H")
    sys.stdout.flush()


def visible_len(s):
    """Longitud del texto ignorando codigos ANSI."""
    return len(re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", s))


# -- caracteres de caja ---------------------------------------------------------
BX = dict(tl="╔", tr="╗", bl="╚", br="╝", h="═", v="║",
          ltl="┌", ltr="┐", lbl="└", lbr="┘", lh="─", lv="│")


def hr(width=None, color=C.BLOOD, char="═"):
    width = width or term_width()
    print(paint(char * width, color))


def box_top(title, width=None, color=C.RED, accent=C.CRIMSON):
    width = width or term_width()
    t = f" {title} "
    left = 3
    line = BX["tl"] + BX["h"] * left + t + BX["h"] * (width - 2 - left - len(t)) + BX["tr"]
    # pinta el titulo en acento, el marco en color base
    pre = paint(BX["tl"] + BX["h"] * left, color)
    mid = paint(t, accent, bold=True)
    post = paint(BX["h"] * (width - 2 - left - len(t)) + BX["tr"], color)
    print(pre + mid + post)


def box_bottom(width=None, color=C.RED):
    width = width or term_width()
    print(paint(BX["bl"] + BX["h"] * (width - 2) + BX["br"], color))


def box_line(content, width=None, color=C.RED, pad=1):
    width = width or term_width()
    inner = width - 2
    vis = visible_len(content)
    space = inner - vis - pad
    if space < 0:
        space = 0
    line = paint(BX["v"], color) + " " * pad + content + " " * space + paint(BX["v"], color)
    print(line)


# ==============================================================================
#  BANNER ANIMADO
# ==============================================================================

LOGO = r"""
 ██▀███  ▓█████ ▓█████▄     ██████ ██░ ██ ▓█████ ███▄    █  ██▓     ▒█████   ███▄    █   ▄████
▓██ ▒ ██▒▓█   ▀ ▒██▀ ██▌  ▒██    ▒▓██░ ██▒▓█   ▀ ██ ▀█   █ ▓██▒    ▒██▒  ██▒ ██ ▀█   █  ██▒ ▀█▒
▓██ ░▄█ ▒▒███   ░██   █▌  ░ ▓██▄  ▒██▀▀██░▒███  ▓██  ▀█ ██▒▒██░    ▒██░  ██▒▓██  ▀█ ██▒▒██░▄▄▄░
▒██▀▀█▄  ▒▓█  ▄ ░▓█▄   ▌    ▒   ██▒░▓█ ░██ ▒▓█  ▄▓██▒  ▐▌██▒▒██░    ▒██   ██░▓██▒  ▐▌██▒░▓█  ██▓
░██▓ ▒██▒░▒████▒░▒████▓   ▒██████▒▒░▓█▒░██▓░▒████▒██░   ▓██░░██████▒░ ████▓▒░▒██░   ▓██░░▒▓███▀▒
░ ▒▓ ░▒▓░░░ ▒░ ░ ▒▒▓  ▒   ▒ ▒▓▒ ▒ ░ ▒ ░░▒░▒░░ ▒░ ░ ▒░   ▒ ▒ ░ ▒░▓  ░░ ▒░▒░▒░ ░ ▒░   ▒ ▒  ░▒   ▒
"""

SUBLOGO = r""">>  P y N e t   S c a n n e r   ·   v2.0  "DRAGONFIRE"  <<"""


def animate_banner():
    width = term_width()
    lines = [ln for ln in LOGO.split("\n") if ln.strip()]
    # degradado vertical sangre -> carmesi -> brasa
    palette = [C.BLOOD, C.RED, C.CRIMSON, C.CRIMSON, C.EMBER, C.GOLD]
    print()
    for i, ln in enumerate(lines):
        col = palette[min(i, len(palette) - 1)]
        pad = max((width - visible_len(ln)) // 2, 0)
        if _USE_COLOR:
            print(" " * pad + gradient(ln, C.BLOOD, col))
            sys.stdout.flush()
            time.sleep(0.045)
        else:
            print(" " * pad + ln)
    # subtitulo centrado
    pad = max((width - visible_len(SUBLOGO)) // 2, 0)
    print()
    print(" " * pad + gradient(SUBLOGO, C.GOLD, C.CRIMSON))
    tag = "redshenlong.com  ·  motor truecolor sin dependencias  ·  uso autorizado"
    pad = max((width - len(tag)) // 2, 0)
    print(" " * pad + paint(tag, C.GRAY, bold=False))
    print()
    hr(width, C.BLOOD)


# ==============================================================================
#  SPINNER
# ==============================================================================

SPIN = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]


# ==============================================================================
#  BASE DE DATOS DE SERVICIOS  (puerto -> nombre legible)
# ==============================================================================

SERVICES = {
    7: "echo", 19: "chargen", 20: "ftp-data", 21: "ftp", 22: "ssh",
    23: "telnet", 25: "smtp", 37: "time", 42: "nameserver", 43: "whois",
    49: "tacacs", 53: "dns", 67: "dhcp", 69: "tftp", 70: "gopher",
    79: "finger", 80: "http", 81: "http-alt", 88: "kerberos", 110: "pop3",
    111: "rpcbind", 113: "ident", 119: "nntp", 123: "ntp", 135: "msrpc",
    137: "netbios-ns", 138: "netbios-dgm", 139: "netbios-ssn", 143: "imap",
    161: "snmp", 162: "snmptrap", 179: "bgp", 194: "irc", 389: "ldap",
    427: "svrloc", 443: "https", 445: "microsoft-ds", 465: "smtps",
    500: "isakmp", 512: "exec", 513: "login", 514: "shell", 515: "printer",
    520: "rip", 523: "db2", 540: "uucp", 548: "afp", 554: "rtsp",
    587: "submission", 593: "http-rpc-epmap", 623: "ipmi", 631: "ipp",
    636: "ldaps", 646: "ldp", 666: "doom", 873: "rsync", 902: "vmware-auth",
    989: "ftps-data", 990: "ftps", 993: "imaps", 995: "pop3s",
    1025: "nfs-or-iis", 1080: "socks", 1099: "rmiregistry", 1194: "openvpn",
    1241: "nessus", 1352: "lotusnotes", 1433: "ms-sql-s", 1434: "ms-sql-m",
    1521: "oracle", 1604: "citrix-ica", 1723: "pptp", 1883: "mqtt",
    1900: "upnp", 2000: "cisco-sccp", 2049: "nfs", 2082: "cpanel",
    2083: "cpanel-ssl", 2086: "whm", 2087: "whm-ssl", 2095: "webmail",
    2096: "webmail-ssl", 2181: "zookeeper", 2222: "ssh-alt", 2375: "docker",
    2376: "docker-ssl", 2379: "etcd", 2483: "oracle-db", 2484: "oracle-ssl",
    3000: "node/grafana", 3128: "squid-proxy", 3268: "globalcat-ldap",
    3306: "mysql", 3389: "ms-wbt-server", 3690: "svn", 4444: "metasploit",
    4505: "salt", 4506: "salt", 4567: "sinatra", 4848: "glassfish",
    5000: "upnp/flask", 5001: "commplex", 5432: "postgresql", 5555: "freeciv/adb",
    5601: "kibana", 5672: "amqp", 5900: "vnc", 5901: "vnc-1", 5984: "couchdb",
    5985: "winrm", 5986: "winrm-ssl", 6000: "x11", 6379: "redis",
    6443: "kubernetes-api", 6660: "irc", 6667: "irc", 7001: "weblogic",
    7077: "spark", 7199: "cassandra-jmx", 7474: "neo4j", 7687: "neo4j-bolt",
    8000: "http-alt", 8008: "http-alt", 8009: "ajp13", 8080: "http-proxy",
    8081: "http-alt", 8086: "influxdb", 8088: "hadoop", 8089: "splunk",
    8090: "http-alt", 8181: "http-alt", 8443: "https-alt", 8500: "consul",
    8888: "http-alt/jupyter", 9000: "sonarqube/php-fpm", 9042: "cassandra",
    9092: "kafka", 9200: "elasticsearch", 9300: "elasticsearch-cluster",
    9418: "git", 9999: "http-alt", 10000: "webmin", 11211: "memcached",
    15672: "rabbitmq-mgmt", 27017: "mongodb", 27018: "mongodb-shard",
    28017: "mongodb-web", 50070: "hadoop-namenode", 61616: "activemq",
}

# puertos "top" para escaneo rapido (subset popular estilo nmap)
TOP_PORTS = sorted(set([
    21, 22, 23, 25, 53, 80, 81, 88, 110, 111, 123, 135, 137, 139, 143, 161,
    179, 389, 443, 445, 465, 500, 514, 515, 548, 554, 587, 631, 636, 873,
    990, 993, 995, 1025, 1080, 1099, 1194, 1433, 1521, 1723, 1883, 1900,
    2049, 2082, 2083, 2086, 2087, 2181, 2222, 2375, 2376, 3000, 3128, 3306,
    3389, 3690, 4444, 4848, 5000, 5432, 5555, 5601, 5672, 5900, 5984, 5985,
    6000, 6379, 6443, 6667, 7001, 7474, 7687, 8000, 8008, 8009, 8080, 8081,
    8086, 8088, 8089, 8443, 8500, 8888, 9000, 9042, 9092, 9200, 9300, 9418,
    10000, 11211, 15672, 27017, 28017, 50070, 61616,
]))


def service_name(port):
    if port in SERVICES:
        return SERVICES[port]
    try:
        return socket.getservbyport(port, "tcp")
    except Exception:
        return "unknown"


# ==============================================================================
#  SONDAS DE BANNER / DETECCION DE VERSION
# ==============================================================================

# probes especificos por puerto: que enviar para provocar un banner
def _probe_for(port, host):
    if port in (80, 8080, 8000, 8008, 8081, 8090, 8181, 8888, 9000, 9999, 3000, 5000):
        return f"HEAD / HTTP/1.0\r\nHost: {host}\r\nUser-Agent: RedShenlong-PyNet/2.0\r\n\r\n".encode()
    if port in (6379,):  # redis
        return b"INFO\r\n"
    if port in (11211,):  # memcached
        return b"version\r\n"
    if port in (9200, 5601):  # elasticsearch / kibana
        return f"GET / HTTP/1.0\r\nHost: {host}\r\n\r\n".encode()
    if port in (27017,):  # mongodb - no texto facil
        return b""
    return b""


def grab_banner(host, port, timeout=2.0):
    """Conecta, intenta TLS en puertos cifrados, y recupera un banner de texto."""
    tls_ports = {443, 465, 636, 993, 995, 990, 8443, 9443, 6443}
    raw = b""
    tls_info = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect((host, port))

        use_tls = port in tls_ports
        if use_tls:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            try:
                sock = ctx.wrap_socket(sock, server_hostname=host)
                cert = sock.getpeercert(binary_form=False)
                tls_info = _summarize_cert(sock)
            except Exception:
                pass

        probe = _probe_for(port, host)
        if probe:
            try:
                sock.sendall(probe)
            except Exception:
                pass
        try:
            raw = sock.recv(2048)
        except socket.timeout:
            raw = b""

        # fallback generico: si no hubo banner y no es un protocolo binario
        # conocido, probamos una peticion HTTP (cubre webs en puertos raros).
        if not raw.strip() and port not in (22, 3306, 5432, 27017, 445, 139, 135):
            try:
                sock.sendall(
                    f"GET / HTTP/1.0\r\nHost: {host}\r\n"
                    f"User-Agent: RedShenlong-PyNet/2.0\r\n\r\n".encode())
                raw = sock.recv(2048)
            except Exception:
                pass
        sock.close()
    except Exception:
        return "", None

    banner = raw.decode("utf-8", errors="replace").strip()
    banner = re.sub(r"[\r\n]+", " | ", banner)[:400]
    return banner, tls_info


def _summarize_cert(ssl_sock):
    try:
        cert = ssl_sock.getpeercert()
        proto = ssl_sock.version()
        if not cert:
            return {"proto": proto}
        subj = dict(x[0] for x in cert.get("subject", []))
        issuer = dict(x[0] for x in cert.get("issuer", []))
        return {
            "proto": proto,
            "cn": subj.get("commonName", "?"),
            "issuer": issuer.get("organizationName", issuer.get("commonName", "?")),
            "expires": cert.get("notAfter", "?"),
        }
    except Exception:
        return None


# -- extraccion de producto + version a partir del banner ----------------------
VERSION_PATTERNS = [
    # (nombre_producto, regex -> captura version)
    ("OpenSSH",      r"OpenSSH[_/ ]([\w\.\-p]+)"),
    ("SSH",          r"SSH-([\d\.]+)-"),
    ("Apache",       r"Apache/?([\d\.]+)?"),
    ("nginx",        r"nginx/?([\d\.]+)?"),
    ("Microsoft-IIS",r"Microsoft-IIS/([\d\.]+)"),
    ("lighttpd",     r"lighttpd/([\d\.]+)"),
    ("vsftpd",       r"vsftpd ([\d\.]+)"),
    ("ProFTPD",      r"ProFTPD ([\d\.\w]+)"),
    ("Pure-FTPd",    r"Pure-FTPd"),
    ("FileZilla",    r"FileZilla Server ?([\d\.]+)?"),
    ("Exim",         r"Exim ([\d\.]+)"),
    ("Postfix",      r"Postfix"),
    ("Sendmail",     r"Sendmail ([\d\.\/]+)"),
    ("Dovecot",      r"Dovecot"),
    ("MariaDB",      r"([\d\.]+)-MariaDB"),
    ("MySQL",        r"(?:mysql[_\- ]|mysqld[_\- ])v?([\d\.]+)"),
    ("PostgreSQL",   r"PostgreSQL ([\d\.]+)"),
    ("Redis",        r"redis_version:([\d\.]+)"),
    ("Memcached",    r"VERSION ([\d\.]+)"),
    ("MongoDB",      r"MongoDB"),
    ("Elasticsearch",r"\"number\"\s*:\s*\"([\d\.]+)\""),
    ("Jenkins",      r"Jenkins"),
    ("Tomcat",       r"Apache-Coyote|Tomcat/?([\d\.]+)?"),
    ("Jetty",        r"Jetty\(?([\d\.\w]+)?"),
    ("PHP",          r"PHP/([\d\.]+)"),
    ("WordPress",    r"WordPress ?([\d\.]+)?"),
    ("Samba",        r"Samba ([\d\.]+)"),
    ("Werkzeug",     r"Werkzeug/([\d\.]+)"),
    ("Gunicorn",     r"gunicorn/?([\d\.]+)?"),
]


def detect_version(banner):
    """Devuelve (producto, version_str) a partir de un banner."""
    if not banner:
        return "", ""
    # Para respuestas HTTP, la cabecera Server: es la fuente mas fiable.
    if banner.startswith("HTTP/"):
        m = re.search(r"Server:\s*([^\s|]+)", banner, re.IGNORECASE)
        if m:
            token = m.group(1)
            if "/" in token:
                p, v = token.split("/", 1)
                return p, v
            return token, ""
    for entry in VERSION_PATTERNS:
        name, pat = entry[0], entry[1]
        m = re.search(pat, banner, re.IGNORECASE)
        if m:
            ver = ""
            if m.groups():
                ver = next((g for g in m.groups() if g), "")
            return name, ver or ""
    # Server: header generico
    m = re.search(r"Server:\s*([^\s|]+)", banner, re.IGNORECASE)
    if m:
        token = m.group(1)
        if "/" in token:
            p, v = token.split("/", 1)
            return p, v
        return token, ""
    return "", ""


# ==============================================================================
#  MOTOR DE VULNERABILIDADES  (heuristico, basado en version/servicio)
# ==============================================================================
# Cada regla: dict con matcher y hallazgo. severidad: crit/high/med/low/info.
# Es un analisis HEURISTICO por banner -> marca "potencial", no explota nada.

def _vparse(v):
    """Convierte '2.4.49' en tupla comparable (2,4,49)."""
    nums = re.findall(r"\d+", v or "")
    return tuple(int(n) for n in nums[:4]) or (0,)


def assess_vulns(port, service, product, version, banner, tls_info):
    findings = []
    b = (banner or "").lower()
    p = (product or "").lower()
    vt = _vparse(version)

    def add(sev, cve, desc):
        findings.append({"sev": sev, "ref": cve, "desc": desc})

    # ---- protocolos inseguros por diseno -----------------------------------
    if port == 23 or service == "telnet":
        add("high", "CWE-319", "Telnet transmite credenciales en texto claro")
    if port == 21 and "ftp" in service:
        add("med", "CWE-319", "FTP sin cifrar; posible login anonimo (probar anonymous)")
    if port in (513, 514, 512):
        add("high", "CWE-319", "Servicio r* (rlogin/rsh) obsoleto y sin cifrar")
    if port == 69:
        add("med", "CWE-306", "TFTP sin autenticacion")
    if port == 161 and service == "snmp":
        add("med", "CWE-1188", "SNMP expuesto; probar community strings 'public'/'private'")
    if port == 79:
        add("low", "CWE-200", "Finger expone info de usuarios")

    # ---- servicios de datos sin auth tipicamente mal configurados ----------
    if port == 6379 or product == "Redis":
        if "noauth" in b or "redis_version" in b:
            add("high", "CWE-306", "Redis accesible sin autenticacion (posible RCE via config)")
        else:
            add("med", "RS-REDIS", "Redis expuesto a la red; verificar 'requirepass'")
    if port in (27017, 28017) or product == "MongoDB":
        add("high", "CWE-306", "MongoDB expuesto; verificar autenticacion habilitada")
    if port in (9200, 9300) or product == "Elasticsearch":
        add("high", "CWE-306", "Elasticsearch expuesto; API sin auth permite leer/borrar indices")
    if port == 11211 or product == "Memcached":
        add("high", "CVE-2018-1000115", "Memcached expuesto: abuso para amplificacion DDoS")
    if port == 5984:
        add("med", "CVE-2017-12635", "CouchDB: posible escalada de privilegios por version")
    if port in (2375, 2376):
        add("crit", "CWE-306", "Docker API expuesta: control total del host = RCE")
    if port == 2379:
        add("high", "CWE-306", "etcd expuesto: posible fuga de secretos del cluster")
    if port in (6443, 8080) and "kubernetes" in service:
        add("high", "CWE-306", "Kubernetes API: verificar RBAC y acceso anonimo")
    if port == 5985 or port == 5986:
        add("med", "RS-WINRM", "WinRM expuesto: superficie para movimiento lateral")

    # ---- SMB / RDP / NetBIOS ----------------------------------------------
    if port == 445 or service == "microsoft-ds":
        add("high", "CVE-2017-0144", "SMB expuesto: verificar MS17-010 (EternalBlue) y SMBv1")
    if port in (137, 138, 139):
        add("med", "CWE-200", "NetBIOS expuesto: fuga de nombres/sesiones")
    if port == 3389 or service == "ms-wbt-server":
        add("high", "CVE-2019-0708", "RDP expuesto: verificar BlueKeep y fuerza bruta")

    # ---- version-especifico (CVEs notables) --------------------------------
    if product == "OpenSSH" and vt:
        if vt < (7, 4):
            add("med", "CVE-2016-10009", f"OpenSSH {version} antiguo: multiples CVEs (user enum, agent)")
        if vt < (9, 0):
            add("low", "RS-SSH", f"OpenSSH {version}: revisar algoritmos debiles y user-enum")
    if product == "Apache" and vt:
        if vt == (2, 4, 49) or vt == (2, 4, 50):
            add("crit", "CVE-2021-41773", "Apache 2.4.49/50: path traversal -> RCE")
        elif vt < (2, 4, 54):
            add("med", "RS-APACHE", f"Apache {version} desactualizado: revisar parches")
    if product == "nginx" and vt and vt < (1, 20):
        add("med", "RS-NGINX", f"nginx {version} antiguo: revisar CVEs de resolver/http2")
    if product == "vsftpd" and version.startswith("2.3.4"):
        add("crit", "CVE-2011-2523", "vsftpd 2.3.4: backdoor con RCE conocido")
    if product == "ProFTPD" and vt and vt[:3] == (1, 3, 5):
        add("crit", "CVE-2015-3306", "ProFTPD 1.3.5: mod_copy permite RCE")
    if product == "Exim" and vt and vt < (4, 92):
        add("crit", "CVE-2019-10149", "Exim <4.92: RCE remoto (The Return of the WIZard)")
    if product == "Microsoft-IIS" and version.startswith("6.0"):
        add("crit", "CVE-2017-7269", "IIS 6.0: buffer overflow en WebDAV -> RCE")
    if product == "PHP" and vt and vt < (7, 4):
        add("med", "RS-PHP", f"PHP {version} fuera de soporte: multiples CVEs")
    if product == "Samba" and vt and vt < (4, 6, 4):
        add("high", "CVE-2017-7494", "Samba <4.6.4: SambaCry RCE (is_known_pipename)")
    if product in ("MySQL", "MariaDB") and vt and vt < (5, 7):
        add("low", "RS-MYSQL", f"{product} {version} antiguo: revisar parches")
    if product == "Jenkins":
        add("med", "RS-JENKINS", "Jenkins expuesto: superficie de RCE si sin auth/desactualizado")

    # ---- TLS debil ---------------------------------------------------------
    if tls_info and tls_info.get("proto"):
        proto = tls_info["proto"]
        if proto in ("TLSv1", "TLSv1.1", "SSLv3", "SSLv2"):
            add("high", "CWE-327", f"Protocolo TLS debil negociado: {proto}")
        exp = tls_info.get("expires")
        if exp and exp != "?":
            try:
                dt = datetime.strptime(exp, "%b %d %H:%M:%S %Y %Z")
                if dt < datetime.utcnow():
                    add("med", "RS-CERT", f"Certificado TLS caducado ({exp})")
            except Exception:
                pass

    # ---- paneles admin expuestos ------------------------------------------
    if port in (10000,):
        add("med", "RS-ADMIN", "Webmin expuesto: historial de CVEs criticos")
    if port in (2082, 2083, 2086, 2087):
        add("low", "RS-ADMIN", "Panel cPanel/WHM expuesto a internet")
    if port in (8089,):
        add("low", "RS-ADMIN", "Splunk management expuesto")

    return findings


SEV_RANK = {"crit": 4, "high": 3, "med": 2, "low": 1, "info": 0}
SEV_COLOR = {"crit": C.CRIT, "high": C.EMBER, "med": C.WARN, "low": C.GOLD, "info": C.GRAY}
SEV_LABEL = {"crit": "CRITICO", "high": "ALTO", "med": "MEDIO", "low": "BAJO", "info": "INFO"}


def port_risk(findings):
    if not findings:
        return "ok"
    return max(findings, key=lambda f: SEV_RANK.get(f["sev"], 0))["sev"]


# ==============================================================================
#  RECONOCIMIENTO DEL OBJETIVO
# ==============================================================================

def resolve_target(target):
    info = {"input": target, "ip": None, "hostname": None, "rdns": None,
            "latency_ms": None, "ttl": None, "os_guess": None}
    try:
        ip = socket.gethostbyname(target)
        info["ip"] = ip
    except socket.gaierror:
        return info
    # reverse DNS
    try:
        info["rdns"] = socket.gethostbyaddr(ip)[0]
    except Exception:
        info["rdns"] = None
    try:
        if target != ip:
            info["hostname"] = target
    except Exception:
        pass
    # ping para latencia + TTL (si hay binario ping)
    info.update(ping_probe(ip))
    return info


def ping_probe(ip):
    out = {"latency_ms": None, "ttl": None, "os_guess": None}
    ping = shutil.which("ping")
    if not ping:
        return out
    try:
        count_flag = "-n" if os.name == "nt" else "-c"
        res = subprocess.run([ping, count_flag, "1", "-w", "2", ip],
                             capture_output=True, text=True, timeout=4)
        text = res.stdout
        m = re.search(r"time[=<]([\d\.]+)\s*ms", text)
        if m:
            out["latency_ms"] = float(m.group(1))
        m = re.search(r"ttl[=:](\d+)", text, re.IGNORECASE)
        if m:
            ttl = int(m.group(1))
            out["ttl"] = ttl
            out["os_guess"] = guess_os_from_ttl(ttl)
    except Exception:
        pass
    return out


def guess_os_from_ttl(ttl):
    if ttl <= 0:
        return None
    if ttl <= 64:
        return "Linux/Unix (TTL~64)"
    if ttl <= 128:
        return "Windows (TTL~128)"
    return "Red/router (TTL~255)"


# ==============================================================================
#  ESCANEO
# ==============================================================================

class ScanState:
    def __init__(self, total):
        self.total = total
        self.done = 0
        self.open = 0
        self.lock = threading.Lock()
        self.results = {}       # port -> dict
        self.new_finds = []     # cola de hallazgos aun no mostrados en vivo
        self.start = time.time()

    def tick_done(self):
        with self.lock:
            self.done += 1

    def add_open(self, port, data):
        with self.lock:
            self.open += 1
            self.results[port] = data
            self.new_finds.append(data)

    def drain_finds(self):
        with self.lock:
            finds = self.new_finds
            self.new_finds = []
        return finds


def scan_port(host, port, state, timeout):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        if result == 0:
            # abierto -> enriquecer
            svc = service_name(port)
            banner, tls = grab_banner(host, port, timeout=2.0)
            # si respondio HTTP en un puerto "desconocido", reclasifica
            if svc == "unknown" and banner.startswith("HTTP/"):
                svc = "http"
            product, version = detect_version(banner)
            if not product and svc not in ("unknown",):
                product = ""
            findings = assess_vulns(port, svc, product, version, banner, tls)
            state.add_open(port, {
                "port": port, "service": svc, "product": product,
                "version": version, "banner": banner, "tls": tls,
                "findings": findings, "risk": port_risk(findings),
            })
    except Exception:
        pass
    finally:
        state.tick_done()


def _clear_line():
    return "\r" + (f"{ESC}K" if _USE_COLOR else " " * term_width() + "\r")


def _live_find_line(r):
    """Linea de descubrimiento en vivo para un puerto abierto."""
    pv = (r["product"] + (" " + r["version"] if r["version"] else "")).strip()
    mark = paint("  [+]", C.OK, bold=True)
    port_s = paint(f"{str(r['port'])+'/tcp':<9}", C.CRIMSON, bold=True)
    svc_s = paint(f"{r['service'][:15]:<16}", C.WHITE)
    pv_s = paint(f"{(pv or '—')[:24]:<25}", C.BONE)
    return f"{mark} {port_s}{svc_s}{pv_s}{risk_badge(r['risk'])}"


def render_progress(state, target_ip, width):
    """Barra de progreso en vivo + feed de puertos descubiertos encima."""
    frame = 0
    bar_w = max(width - 46, 20)
    while state.done < state.total:
        # 1) volcar los puertos recien descubiertos ENCIMA de la barra
        finds = state.drain_finds()
        if finds:
            sys.stdout.write(_clear_line())
            for r in sorted(finds, key=lambda x: x["port"]):
                print(_live_find_line(r))
        with state.lock:
            done, total, opn = state.done, state.total, state.open
        pct = done / total if total else 1
        filled = int(bar_w * pct)
        elapsed = time.time() - state.start
        rate = done / elapsed if elapsed > 0 else 0
        eta = (total - done) / rate if rate > 0 else 0

        bar = ""
        if _USE_COLOR:
            for i in range(bar_w):
                if i < filled:
                    bar += fg(lerp(C.BLOOD, C.CRIMSON, i / bar_w)) + "█"
                else:
                    bar += fg(C.DIM) + "░"
            bar += RESET
        else:
            bar = "#" * filled + "-" * (bar_w - filled)

        sp = paint(SPIN[frame % len(SPIN)], C.CRIMSON)
        line = (f"\r  {sp} {bar} "
                f"{paint(f'{pct*100:5.1f}%', C.GOLD, bold=True)} "
                f"{paint(f'{done}/{total}', C.BONE)} "
                f"{paint(f'▲{opn}', C.OK, bold=True)} "
                f"{paint(f'{rate:5.0f} p/s', C.GRAY)} "
                f"{paint(f'ETA {eta:4.0f}s', C.GRAY)}")
        sys.stdout.write(line + " " * 4)
        sys.stdout.flush()
        frame += 1
        time.sleep(0.08)
    # volcar los ultimos hallazgos pendientes y limpiar la barra
    finds = state.drain_finds()
    if finds:
        sys.stdout.write(_clear_line())
        for r in sorted(finds, key=lambda x: x["port"]):
            print(_live_find_line(r))
    sys.stdout.write(_clear_line())
    sys.stdout.flush()


def run_scan(host, ports, workers, timeout):
    state = ScanState(len(ports))
    width = term_width()
    prog = threading.Thread(target=render_progress, args=(state, host, width), daemon=True)
    prog.start()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for p in ports:
            ex.submit(scan_port, host, p, state, timeout)
    prog.join(timeout=1.0)
    return state


# ==============================================================================
#  RENDER DE RESULTADOS
# ==============================================================================

def print_recon(info):
    width = term_width()
    box_top("RECONOCIMIENTO DEL OBJETIVO", width, C.RED, C.GOLD)

    def row(k, v, vc=C.WHITE):
        label = paint(f"{k:<16}", C.GRAY)
        box_line(f"{label}{paint(str(v), vc, bold=True)}", width, C.RED)

    row("Objetivo", info["input"], C.CRIMSON)
    row("Direccion IP", info["ip"] or "no resuelta", C.WHITE if info["ip"] else C.CRIT)
    if info.get("rdns"):
        row("DNS inverso", info["rdns"], C.CYANACC)
    if info.get("latency_ms") is not None:
        row("Latencia", f"{info['latency_ms']} ms", C.OK)
    if info.get("ttl"):
        row("TTL", info["ttl"], C.BONE)
    if info.get("os_guess"):
        row("SO probable", info["os_guess"], C.GOLD)
    box_bottom(width, C.RED)
    print()


def risk_badge(risk):
    if risk == "ok":
        return paint("● SEGURO", C.OK, bold=True)
    sev = risk
    return paint(f"● {SEV_LABEL.get(sev, sev.upper())}", SEV_COLOR.get(sev, C.GRAY), bold=True)


def print_results_table(state):
    width = term_width()
    results = sorted(state.results.values(), key=lambda r: r["port"])
    box_top(f"PUERTOS ABIERTOS  ({len(results)} encontrados)", width, C.RED, C.GOLD)

    if not results:
        box_line(paint("No se detectaron puertos abiertos en el rango escaneado.", C.GRAY),
                 width, C.RED)
        box_bottom(width, C.RED)
        print()
        return

    # cabecera
    header = (paint(f"{'PUERTO':<9}", C.GOLD, bold=True)
              + paint(f"{'SERVICIO':<16}", C.GOLD, bold=True)
              + paint(f"{'PRODUCTO / VERSION':<26}", C.GOLD, bold=True)
              + paint("RIESGO", C.GOLD, bold=True))
    box_line(header, width, C.RED)
    box_line(paint("─" * (width - 4), C.BLOOD), width, C.RED)

    for r in results:
        pv = (r["product"] + (" " + r["version"] if r["version"] else "")).strip() or "—"
        pv = pv[:25]
        port_s = paint(f"{str(r['port'])+'/tcp':<9}", C.CRIMSON, bold=True)
        svc_s = paint(f"{r['service'][:15]:<16}", C.WHITE)
        pv_s = paint(f"{pv:<26}", C.BONE)
        box_line(port_s + svc_s + pv_s + risk_badge(r["risk"]), width, C.RED)

        # hallazgos de vulnerabilidad bajo el puerto
        for f in sorted(r["findings"], key=lambda x: -SEV_RANK.get(x["sev"], 0)):
            tag = paint(f"  └─[{SEV_LABEL.get(f['sev'],'?')}]", SEV_COLOR.get(f["sev"], C.GRAY), bold=True)
            ref = paint(f"{f['ref']}", C.CYANACC)
            desc = paint(f["desc"], C.BONE)
            box_line(f"{tag} {ref}  {desc}"[:width - 6], width, C.RED)
        # banner (abreviado)
        if r["banner"]:
            bn = paint("  banner: ", C.DIM) + paint(r["banner"][:width - 18], C.DIM)
            box_line(bn, width, C.RED)
    box_bottom(width, C.RED)
    print()


def print_summary(state, info, scan_meta):
    width = term_width()
    results = list(state.results.values())
    counts = {"crit": 0, "high": 0, "med": 0, "low": 0}
    for r in results:
        for f in r["findings"]:
            if f["sev"] in counts:
                counts[f["sev"]] += 1
    elapsed = time.time() - state.start

    box_top("RESUMEN EJECUTIVO", width, C.RED, C.GOLD)

    def row(k, v, vc=C.WHITE):
        box_line(paint(f"{k:<22}", C.GRAY) + paint(str(v), vc, bold=True), width, C.RED)

    row("Objetivo", f"{info['input']}  ({info.get('ip','?')})", C.CRIMSON)
    row("Puertos escaneados", f"{state.total:,}", C.WHITE)
    row("Puertos abiertos", state.open, C.OK)
    row("Duracion", f"{elapsed:.1f}s  ({state.total/elapsed:,.0f} puertos/s)" if elapsed else "—", C.BONE)
    box_line(paint("─" * (width - 4), C.BLOOD), width, C.RED)

    # medidor de riesgo
    total_v = sum(counts.values())
    gauge = (paint(f"⬤ {counts['crit']} CRIT", C.CRIT, bold=True) + "   "
             + paint(f"⬤ {counts['high']} ALTO", C.EMBER, bold=True) + "   "
             + paint(f"⬤ {counts['med']} MEDIO", C.WARN, bold=True) + "   "
             + paint(f"⬤ {counts['low']} BAJO", C.GOLD, bold=True))
    box_line(paint("Hallazgos: ", C.GRAY) + gauge, width, C.RED)

    # veredicto
    if counts["crit"]:
        verdict = paint("⚠ SUPERFICIE CRITICA EXPUESTA — accion inmediata recomendada", C.CRIT, bold=True)
    elif counts["high"]:
        verdict = paint("⚠ Riesgo alto detectado — priorizar remediacion", C.EMBER, bold=True)
    elif total_v:
        verdict = paint("Riesgo moderado/bajo — revisar hallazgos", C.WARN, bold=True)
    else:
        verdict = paint("Sin vulnerabilidades heuristicas evidentes", C.OK, bold=True)
    box_line(verdict, width, C.RED)
    box_bottom(width, C.RED)
    print()


# ==============================================================================
#  EXPORTACION DE INFORMES
# ==============================================================================

def export_reports(state, info, scan_meta, basedir="reportes"):
    os.makedirs(basedir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe = re.sub(r"[^\w\.-]", "_", info["input"])
    base = os.path.join(basedir, f"redshenlong_{safe}_{stamp}")

    results = sorted(state.results.values(), key=lambda r: r["port"])
    payload = {
        "scanner": "RedShenlong PyNet Scanner v2.0",
        "generated": datetime.now().isoformat(),
        "target": info,
        "scan": scan_meta,
        "open_ports": results,
    }
    # JSON
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    # TXT
    with open(base + ".txt", "w", encoding="utf-8") as f:
        f.write(f"RedShenlong PyNet Scanner v2.0 - Informe\n")
        f.write(f"Objetivo: {info['input']} ({info.get('ip')})\n")
        f.write(f"Fecha: {datetime.now()}\n")
        f.write(f"Puertos abiertos: {state.open}\n\n")
        for r in results:
            pv = (r["product"] + " " + r["version"]).strip()
            f.write(f"[{r['port']}/tcp] {r['service']}  {pv}  riesgo={r['risk']}\n")
            for fi in r["findings"]:
                f.write(f"    - [{fi['sev'].upper()}] {fi['ref']}: {fi['desc']}\n")
            if r["banner"]:
                f.write(f"    banner: {r['banner']}\n")
    # HTML (con la marca roja)
    with open(base + ".html", "w", encoding="utf-8") as f:
        f.write(_html_report(payload))
    return base


def _html_report(payload):
    t = payload["target"]
    rows = []
    for r in payload["open_ports"]:
        pv = (r["product"] + " " + r["version"]).strip() or "—"
        finds = "".join(
            f"<li class='sev-{fi['sev']}'><b>{fi['sev'].upper()}</b> "
            f"<span class='ref'>{fi['ref']}</span> — {fi['desc']}</li>"
            for fi in r["findings"]) or "<li class='none'>sin hallazgos</li>"
        banner = (r["banner"] or "").replace("<", "&lt;")
        rows.append(f"""<tr>
          <td class='port'>{r['port']}/tcp</td>
          <td>{r['service']}</td>
          <td>{pv}</td>
          <td class='risk risk-{r['risk']}'>{r['risk'].upper()}</td>
          <td><ul class='finds'>{finds}</ul><code>{banner}</code></td></tr>""")
    return f"""<!doctype html><html lang='es'><head><meta charset='utf-8'>
<meta name='viewport' content='width=device-width,initial-scale=1'>
<title>RedShenlong · Informe {t['input']}</title>
<style>
:root{{--red:#e11d27;--crimson:#ff2d37;--bg:#0c0a0b;--panel:#161012;--line:#2a1618;--txt:#eee;}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--txt);
font-family:'Segoe UI',system-ui,sans-serif;line-height:1.5}}
header{{background:linear-gradient(135deg,#46040 0%,var(--red) 60%,var(--crimson) 100%);
padding:32px 24px;border-bottom:3px solid var(--crimson)}}
header h1{{margin:0;font-size:28px;letter-spacing:2px}}
header .sub{{opacity:.85;font-size:14px}}
.wrap{{max-width:1100px;margin:0 auto;padding:24px}}
.meta{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:20px 0}}
.meta div{{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px}}
.meta span{{display:block;color:#b88;font-size:12px;text-transform:uppercase;letter-spacing:1px}}
.meta b{{font-size:18px;color:var(--crimson)}}
table{{width:100%;border-collapse:collapse;background:var(--panel);border-radius:12px;overflow:hidden}}
th,td{{padding:12px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}}
th{{background:#1d1012;color:var(--crimson);text-transform:uppercase;font-size:12px;letter-spacing:1px}}
.port{{font-weight:700;color:var(--crimson)}}
.risk{{font-weight:700}}.risk-crit{{color:#ff3b46}}.risk-high{{color:#ff7a3c}}
.risk-med{{color:#f5b42d}}.risk-low{{color:#ffd24a}}.risk-ok{{color:#28d282}}
ul.finds{{margin:0;padding-left:16px;font-size:13px}}
.sev-crit{{color:#ff3b46}}.sev-high{{color:#ff7a3c}}.sev-med{{color:#f5b42d}}.sev-low{{color:#ffd24a}}
.none{{color:#28d282;list-style:none;margin-left:-16px}}
.ref{{color:#5ac8dc;font-family:monospace}}
code{{display:block;margin-top:6px;color:#777;font-size:11px;word-break:break-all}}
footer{{text-align:center;padding:24px;color:#775;font-size:12px}}
</style></head><body>
<header><div class='wrap'><h1>🐉 REDSHENLONG · PyNet Scanner</h1>
<div class='sub'>Informe de reconocimiento — {payload['generated']}</div></div></header>
<div class='wrap'>
<div class='meta'>
<div><span>Objetivo</span><b>{t['input']}</b></div>
<div><span>IP</span><b>{t.get('ip','?')}</b></div>
<div><span>DNS inverso</span><b>{t.get('rdns') or '—'}</b></div>
<div><span>SO probable</span><b>{t.get('os_guess') or '—'}</b></div>
<div><span>Puertos abiertos</span><b>{len(payload['open_ports'])}</b></div>
</div>
<table><thead><tr><th>Puerto</th><th>Servicio</th><th>Producto</th><th>Riesgo</th><th>Hallazgos / Banner</th></tr></thead>
<tbody>{''.join(rows) or '<tr><td colspan=5>Sin puertos abiertos</td></tr>'}</tbody></table>
</div>
<footer>Generado por RedShenlong PyNet Scanner v2.0 · redshenlong.com · Uso autorizado unicamente</footer>
</body></html>"""


# ==============================================================================
#  INTERFAZ / MENU
# ==============================================================================

def ask(label, color=C.CRIMSON):
    arrow = paint("➤", C.RED, bold=True)
    try:
        val = input(f"  {arrow} {paint(label, C.BONE)}{fg(color)} ")
    finally:
        sys.stdout.write(RESET)
    return val.strip()


def menu_scan_mode():
    width = term_width()
    box_top("MODO DE ESCANEO", width, C.RED, C.GOLD)
    opts = [
        ("1", "RAPIDO", f"~{len(TOP_PORTS)} puertos mas comunes (segundos)"),
        ("2", "COMPLETO", "espectro total TCP 1-65535 (profundo)"),
        ("3", "PERSONALIZADO", "rango/lista propia  ej: 22,80,443,8000-8100"),
    ]
    for k, name, desc in opts:
        line = (paint(f"[{k}]", C.GOLD, bold=True) + " "
                + paint(f"{name:<14}", C.CRIMSON, bold=True)
                + paint(desc, C.GRAY))
        box_line(line, width, C.RED)
    box_bottom(width, C.RED)
    choice = ask("Selecciona modo [1/2/3]:", C.GOLD)
    return choice or "1"


def parse_ports(spec):
    ports = set()
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            try:
                ports.update(range(int(a), int(b) + 1))
            except ValueError:
                pass
        else:
            try:
                ports.add(int(part))
            except ValueError:
                pass
    return sorted(p for p in ports if 1 <= p <= 65535)


def confirm_authorization(info):
    """Recordatorio etico/legal antes de escanear un objetivo."""
    width = term_width()
    box_top("AVISO DE USO AUTORIZADO", width, C.CRIT, C.GOLD)
    msg = [
        "Vas a escanear activamente un objetivo. Esto solo es legal con",
        "autorizacion explicita del propietario del sistema o la red.",
        "El escaneo no autorizado puede constituir un delito.",
    ]
    for m in msg:
        box_line(paint(m, C.BONE), width, C.CRIT)
    box_bottom(width, C.CRIT)
    ans = ask(f"Confirmas que tienes permiso para escanear {info['input']}? [s/N]:", C.CRIT)
    return ans.lower() in ("s", "si", "sí", "y", "yes")


def main():
    hide_cursor()
    clear()
    animate_banner()
    show_cursor()

    try:
        target = ask("Ingresa IP o dominio a escanear:", C.CRIMSON)
        if not target:
            print(paint("\n  [!] Debes ingresar un objetivo valido.", C.CRIT, bold=True))
            return

        # reconocimiento
        sys.stdout.write(paint(f"\n  {SPIN[0]} Resolviendo objetivo...", C.GRAY))
        sys.stdout.flush()
        info = resolve_target(target)
        sys.stdout.write("\r" + " " * 40 + "\r")

        if not info["ip"]:
            print(paint("\n  [!] No se pudo resolver el objetivo.", C.CRIT, bold=True))
            return

        print()
        print_recon(info)

        # autorizacion
        if not confirm_authorization(info):
            print(paint("\n  [!] Escaneo cancelado. Sin confirmacion de autorizacion.", C.WARN, bold=True))
            return

        # modo
        mode = menu_scan_mode()
        if mode == "2":
            ports = list(range(1, 65536))
            mode_name = "COMPLETO (1-65535)"
        elif mode == "3":
            spec = ask("Puertos (ej 22,80,443,8000-8100):", C.GOLD)
            ports = parse_ports(spec)
            mode_name = f"PERSONALIZADO ({len(ports)} puertos)"
            if not ports:
                print(paint("  [!] Especificacion de puertos invalida.", C.CRIT, bold=True))
                return
        else:
            ports = TOP_PORTS[:]
            mode_name = f"RAPIDO ({len(ports)} puertos)"

        workers = min(600, max(50, len(ports)))
        timeout = 0.5 if len(ports) > 5000 else 0.8

        print()
        hr(term_width(), C.BLOOD)
        print(paint(f"  ⚡ Lanzando escaneo {mode_name} sobre {info['ip']}  "
                    f"[{workers} hilos]", C.CRIMSON, bold=True))
        print(paint("  Puertos abiertos (aparecen en vivo al detectarse):", C.GRAY))
        print()

        hide_cursor()
        state = run_scan(info["ip"], ports, workers, timeout)
        show_cursor()

        scan_meta = {"mode": mode_name, "ports_scanned": len(ports),
                     "workers": workers, "timeout": timeout}

        print()
        print_results_table(state)
        print_summary(state, info, scan_meta)

        # exportar
        ans = ask("Exportar informe (JSON/TXT/HTML)? [S/n]:", C.GOLD)
        if ans.lower() not in ("n", "no"):
            default_dir = os.path.abspath("reportes")
            print(paint(f"  Carpeta por defecto: {default_dir}", C.GRAY))
            dest = ask("Pulsa Enter para usarla, o escribe otra ruta:", C.GOLD)
            dest = os.path.expanduser(dest) if dest else default_dir
            try:
                base = export_reports(state, info, scan_meta, basedir=dest)
                print(paint(f"\n  ✔ Informes guardados en {os.path.abspath(dest)}:", C.OK, bold=True))
                for ext in (".html", ".json", ".txt"):
                    print(paint(f"      {os.path.basename(base + ext)}", C.CYANACC))
                print(paint(f"\n  Abre el .html para ver el informe con la marca RedShenlong.", C.GRAY))
            except (OSError, PermissionError) as e:
                print(paint(f"\n  [!] No se pudo guardar en '{dest}': {e}", C.CRIT, bold=True))
                print(paint("      Prueba con otra ruta donde tengas permisos de escritura.", C.GRAY))

        print()
        hr(term_width(), C.BLOOD)
        print(gradient("  🐉 RedShenlong PyNet Scanner · escaneo completado · redshenlong.com",
                       C.CRIMSON, C.GOLD))
        print()

    except KeyboardInterrupt:
        show_cursor()
        print(paint("\n\n  [!] Interrumpido por el usuario. Saliendo.", C.WARN, bold=True))
        os._exit(0)
    finally:
        show_cursor()


if __name__ == "__main__":
    main()
