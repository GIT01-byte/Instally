from data.catalog_loader import _is_available_for_os


def test_catalog_os_filtering():
    assert _is_available_for_os({"choco": "x"}, "windows")
    assert _is_available_for_os({"apt": "x"}, "linux")
    assert not _is_available_for_os({"name": "empty"}, "windows")
    assert not _is_available_for_os({"name": "empty"}, "linux")
    assert _is_available_for_os({"download_url": "https://example.invalid/a.zip"}, "linux")
