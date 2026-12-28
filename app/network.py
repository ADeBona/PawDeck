"""Find the addresses of this PC that a tablet on the same network can open."""
import ctypes
import ipaddress
import socket
from ctypes import wintypes as W

import psutil


def gateways():
    """Read the routers in the Windows routing table. A VPN normally adds routes without one."""
    read = ctypes.windll.iphlpapi.GetIpForwardTable
    size = W.ULONG(0)
    read(None, ctypes.byref(size), False)
    table = (W.DWORD * (size.value // 4 + 140))()  # Space for ten more rows of 14 values.
    size = W.ULONG(ctypes.sizeof(table))
    if read(table, ctypes.byref(size), False):
        return []
    rows = (table[1 + 14 * i:15 + 14 * i] for i in range(table[0]))
    return [ipaddress.IPv4Address(row[3].to_bytes(4, "little"))
            for row in rows if row[0] == row[1] == 0 and row[3]]


def default_address():
    """Select the local route without transmitting UDP data."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
        except OSError:
            return None


def private(ip):
    address = ipaddress.ip_address(ip)
    return address.is_private and not address.is_loopback and not address.is_link_local


def lan_addresses():
    """Return each private address that shares a network with a router."""
    routers = gateways()
    found = [a.address for group in psutil.net_if_addrs().values() for a in group
             if a.family == socket.AF_INET and a.netmask and private(a.address)
             and any(r in ipaddress.ip_network(f"{a.address}/{a.netmask}", strict=False) for r in routers)]
    ip = None if found else default_address()
    return sorted(set(found)) or ([ip] if ip and private(ip) else [])
