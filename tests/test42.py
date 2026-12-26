from test41 import *
from StremioPL import player
player.ActionMap.reset_mock()
p=player.FilmPlayer(MagicMock(),None,'tt123',5001)
actions=player.ActionMap.call_args.args[1]
assert 'yellow' not in actions and 'audioSelection' not in actions
assert actions['subtitleSelection']==p.menu_subs
assert actions['red']==p.diagnostics
actions['subtitleSelection']()
assert p.session.openWithCallback.call_args.kwargs['title']=='Subtitles'
print('Subtitle menu OK, native audio unbound by plugin')
