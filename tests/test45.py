from test44 import *
from StremioPL import i18n
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
with TemporaryDirectory() as d:
    with patch.object(i18n, 'PATH', d+'/language'):
        assert i18n.language() == 'pl'
        i18n.set_language('en')
        assert i18n.language() == 'en'
        assert i18n.tr('Ustawienia') == 'Settings'
        b = ui.Browser(MagicMock())
        b.home()
        assert 'Movies' in [x[0] for x in b.rows]
        b.choose('settings')
        assert 'Settings' == b.title_text
        i18n.set_language('pl')
        assert i18n.tr('Ustawienia') == 'Ustawienia'
print('Language settings OK')
