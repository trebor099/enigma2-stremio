"""Language persistence, menu navigation and translation coverage."""
from test44 import *
from StremioPL import i18n
from StremioPL.pl import PL
import ast
import re

with TemporaryDirectory() as d, patch.object(i18n, "PATH", d + "/language"):
    assert i18n.language() == "en"
    for current, target, settings, movies in [
        ("en", "pl", "Ustawienia", "Filmy"),
        ("pl", "en", "Settings", "Movies"),
    ]:
        browser = ui.Browser(MagicMock())
        browser["items"].getSelectedIndex.return_value = 0
        browser.home()
        assert i18n.language() == current
        browser.choose("settings")
        browser.choose("language")
        assert browser.title_text == settings
        assert Path(i18n.PATH).read_text() == target
        browser.back()
        assert browser.rows[0][0] == movies
        reopened = ui.Browser(MagicMock())
        reopened.home()
        assert reopened.rows[0][0] == movies
    Path(i18n.PATH).write_bytes(b"\xff")
    assert i18n.language() == "en"

def placeholders(text):
    return re.findall(r"%[+.0-9]*[dfs%]", text)

for path in Path(i18n.__file__).parent.glob("*.py"):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "tr":
            arg = node.args[0]
            if isinstance(arg, ast.IfExp):
                sources = [ast.literal_eval(arg.body), ast.literal_eval(arg.orelse)]
            elif path.name == "metadata.py" and isinstance(arg, ast.Name) and arg.id == "label":
                sources = ["Year", "Genre", "Runtime", "Rating", "Director", "Cast"]
            else:
                sources = [ast.literal_eval(arg)]
            for source in sources:
                assert source in PL, source
                assert placeholders(source) == placeholders(PL[source]), source
print("English default, language persistence, navigation and Polish coverage OK")
