"""Petit convertisseur d'adresses IP, pour l'exemple."""
import ipaddress


def to_ipv6(ipv4):
    """192.168.1.10 -> ::ffff:192.168.1.10 (IPv4 notée en IPv6)"""
    return str(ipaddress.IPv6Address(f"::ffff:{ipaddress.IPv4Address(ipv4)}"))


def to_ipv4(ipv6):
    """::ffff:192.168.1.10 -> 192.168.1.10"""
    return str(ipaddress.IPv6Address(ipv6).ipv4_mapped)
