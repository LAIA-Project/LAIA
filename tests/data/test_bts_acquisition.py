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

def test_default_download_only_requests_pre_q4_months(tmp_path, monkeypatch):
    import io
    from scripts.data import download_bts

    dates = [f'{year}-{month:02d}' for year in (2022, 2023) for month in range(1, 13)]
    html = ''.join(f'<a href="/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{p.replace("-", "_")}.zip">x</a>' for p in dates)
    monkeypatch.setattr(download_bts, 'urlopen', lambda *args, **kwargs: io.BytesIO(html.encode()))
    requested = []
    def record(partition, *args):
        requested.append(partition)
        return dict(partition=partition, bytes=1, column_count=1)

    monkeypatch.setattr(download_bts, 'acquire', record)
    download_bts.download(tmp_path, workers=1)
    assert requested == dates[:21]
