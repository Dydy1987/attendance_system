"""
network_utils.py — IP detection and CIDR validation helpers.

These utilities form the IoT/Wi-Fi verification layer of the attendance system.
A student's device is treated as an IoT node; its presence on the approved
classroom network is the primary indicator of physical attendance.
"""

import ipaddress


def get_client_ip(request):
    """
    Return the real client IP address from a Flask request object.

    When the Flask app is deployed behind Nginx or another reverse proxy,
    the X-Forwarded-For header contains the original client IP as the
    first comma-separated value. We use that when present; otherwise we
    fall back to request.remote_addr (direct connection IP).

    Note: In a production environment, only trust X-Forwarded-For if the
    request came through a known, trusted proxy. Blindly trusting this
    header on a publicly exposed server allows IP spoofing.
    """
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # X-Forwarded-For can be a comma-separated list: "client, proxy1, proxy2"
        # The leftmost value is the original client IP.
        return forwarded_for.split(",")[0].strip()
    return request.remote_addr


def is_ip_allowed(ip_address_str, allowed_network_str):
    """
    Return True if ip_address_str falls within the CIDR allowed_network_str.

    Args:
        ip_address_str   (str): e.g. "192.168.1.45"
        allowed_network_str (str): e.g. "192.168.1.0/24"

    Returns:
        bool: True if the IP is within the network, False otherwise.

    CIDR examples:
        192.168.1.0/24  → covers 192.168.1.0 – 192.168.1.255
        10.0.2.0/24     → typical VirtualBox NAT range
        0.0.0.0/0       → allow all IPv4 (use for dev/testing only)

    IP-based verification is just one layer of the attendance validation
    pipeline. It should always be combined with:
        - Student matric number
        - Device token (UUID issued at registration)
        - Time-window check (course start_time / end_time)
    """
    try:
        ip  = ipaddress.ip_address(ip_address_str)
        net = ipaddress.ip_network(allowed_network_str, strict=False)
        return ip in net
    except ValueError:
        # Malformed IP or network string — deny by default
        return False


def describe_ip(ip_address_str):
    """
    Return a human-readable description of an IP address type.
    Useful for the /detect-ip diagnostic page.
    """
    try:
        ip = ipaddress.ip_address(ip_address_str)
        if ip.is_loopback:
            return "Loopback (localhost — development only)"
        if ip.is_private:
            return "Private / local network address (typical classroom Wi-Fi IP)"
        if ip.is_link_local:
            return "Link-local address (169.254.x.x — APIPA / no DHCP)"
        if ip.is_global:
            return "Public / global IP address"
        return "Other / special-use address"
    except ValueError:
        return "Invalid IP address"
