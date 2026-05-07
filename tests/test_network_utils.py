"""
test_network_utils.py
Unit tests for the network_utils module (IP detection and CIDR validation).
"""

import pytest
from network_utils import is_ip_allowed, describe_ip


class TestIsIpAllowed:
    def test_ip_in_range(self):
        assert is_ip_allowed("192.168.1.45", "192.168.1.0/24") is True

    def test_ip_out_of_range(self):
        assert is_ip_allowed("192.168.2.1", "192.168.1.0/24") is False

    def test_allow_all(self):
        assert is_ip_allowed("8.8.8.8", "0.0.0.0/0") is True

    def test_loopback_in_loopback_range(self):
        assert is_ip_allowed("127.0.0.1", "127.0.0.0/8") is True

    def test_loopback_not_in_classroom(self):
        assert is_ip_allowed("127.0.0.1", "192.168.1.0/24") is False

    def test_exact_host_mask(self):
        assert is_ip_allowed("10.0.0.5", "10.0.0.5/32") is True
        assert is_ip_allowed("10.0.0.6", "10.0.0.5/32") is False

    def test_malformed_ip(self):
        assert is_ip_allowed("not.an.ip", "192.168.1.0/24") is False

    def test_malformed_network(self):
        assert is_ip_allowed("192.168.1.1", "not-a-network") is False

    def test_empty_strings(self):
        assert is_ip_allowed("", "") is False

    def test_class_a_private(self):
        assert is_ip_allowed("10.99.1.200", "10.0.0.0/8") is True

    def test_virtualbox_nat_range(self):
        assert is_ip_allowed("10.0.2.15", "10.0.2.0/24") is True

    def test_broader_range_includes_ip(self):
        assert is_ip_allowed("172.16.5.100", "172.16.0.0/16") is True


class TestDescribeIp:
    def test_loopback(self):
        result = describe_ip("127.0.0.1")
        assert "loopback" in result.lower() or "localhost" in result.lower()

    def test_private(self):
        result = describe_ip("192.168.1.1")
        assert "private" in result.lower() or "local" in result.lower()

    def test_public(self):
        result = describe_ip("8.8.8.8")
        assert "public" in result.lower() or "global" in result.lower()

    def test_invalid(self):
        result = describe_ip("notanip")
        assert "invalid" in result.lower()
