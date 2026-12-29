import os
import sys
import time
from unittest.mock import Mock

import pytest

from wikidata_dl import cli, wikidata


def test_cli_sleeps_only_for_downloads(tmp_path, monkeypatch):
    query = tmp_path / 'query.sparql'
    query.touch()
    cache = tmp_path / 'en'
    cache.mkdir()
    (cache / 'Q1.json').touch()
    (cache / 'Q2.json').touch()
    os.utime(cache / 'Q2.json', (100, 100))
    result = (
        'item,lastUpdated\n'
        'http://www.wikidata.org/entity/Q1,\n'
        'http://www.wikidata.org/entity/Q2,1970-01-01T00:00:01Z\n'
        'http://www.wikidata.org/entity/Q3,\n'
    )
    page = Mock()
    page.return_value.data = {'wikibase': 'Q3', 'label': 'Life', 'title': 'Life', 'description': 'Life'}
    page.return_value.cache = {'wikidata': {'response': '{"entities": {"Q3": {}}}'}}
    sleep = Mock()
    monkeypatch.setattr(wikidata, 'get', Mock(return_value=result))
    monkeypatch.setattr(wikidata.wptools, 'page', page)
    monkeypatch.setattr(time, 'sleep', sleep)
    monkeypatch.setattr(sys, 'argv', ['wikidata-dl', '-i', '-s', '3', '-d', str(tmp_path), str(query)])

    cli.main()

    page.assert_called_once_with(wikibase='Q3', lang='en', silent=True, verbose=False)
    assert (cache / 'Q3.json').exists()
    sleep.assert_called_once_with(3)


@pytest.mark.parametrize('error', [None, ValueError('Failed to fetch')])
def test_download_sleeps_after_checking_expired_item(tmp_path, monkeypatch, error):
    (tmp_path / 'Q1.json').touch()
    page = Mock()
    page.return_value.get_wikidata.side_effect = error
    page.return_value.data = {'modified': {'wikidata': '2000-01-01T00:00:00Z'}}
    sleep = Mock()
    monkeypatch.setattr(wikidata.wptools, 'page', page)
    monkeypatch.setattr(time, 'sleep', sleep)

    wikidata.download('Q1', tmp_path, 0, 'en', sleep=2)

    page.return_value.get_wikidata.assert_called_once()
    sleep.assert_called_once_with(2)


def test_interrupted_download_does_not_sleep(tmp_path, monkeypatch):
    page = Mock()
    page.return_value.get_wikidata.side_effect = KeyboardInterrupt
    sleep = Mock()
    monkeypatch.setattr(wikidata.wptools, 'page', page)
    monkeypatch.setattr(time, 'sleep', sleep)

    with pytest.raises(KeyboardInterrupt):
        wikidata.download('Q1', tmp_path, 0, 'en', sleep=3)
    sleep.assert_not_called()
