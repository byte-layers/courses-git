import pytest

import ipconvert


def test_to_ipv6():
    assert ipconvert.to_ipv6("192.168.1.10") == "::ffff:192.168.1.10"


def test_refuse_une_adresse_invalide():
    with pytest.raises(ValueError):
        ipconvert.to_ipv6("999.1.1.1")


def test_to_ipv4():
    assert ipconvert.to_ipv4("::ffff:192.168.1.10") == "192.168.1.10"
