"""Verify archive discovery boundaries using local HTML, without downloading."""
from scripts.data.download_bts import ArchiveLinks


def test_official_archive_discovery_and_december_variant():
    # Include legacy/current names, another host and the marketing-carrier table
    # to ensure only the intended official reporting-carrier URL is selected.
    links = ArchiveLinks()
    links.feed('''<a href="/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2023_12.zip">legacy</a>
    <a href="/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2023_12.zip">current</a>
    <a href="https://example.org/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2022_1.zip">untrusted</a>
    <a href="/PREZIP/On_Time_Marketing_Carrier_On_Time_Performance_2022_1.zip">wrong table</a>''')
    assert list(links.links) == ['2023-12']
    assert '(1987_present)' not in links.links['2023-12']
