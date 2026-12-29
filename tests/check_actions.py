"""Check actual Enigma2 ActionMap context expressions without a receiver."""
import ast
import os
import StremioPL

for filename, expected in [
    ('ui.py', ['OkCancelActions', 'DirectionActions', 'ColorActions']),
    ('player.py', ['ColorActions', 'InfobarSubtitleSelectionActions', 'OkCancelActions', 'MoviePlayerActions'])
]:
    path = os.path.join(os.path.dirname(StremioPL.__file__), filename)
    with open(path, 'rb') as source:
        tree = ast.parse(source.read(), path)
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
             and getattr(node.func, 'id', None) == 'ActionMap']
    assert len(calls) == 1
    contexts = calls[0].args[0]
    assert isinstance(contexts, ast.List)
    for item in contexts.elts:
        assert isinstance(item, ast.Call) and getattr(item.func, 'id', None) == 'str'
    result = eval(compile(ast.Expression(contexts), path, 'eval'), {'__builtins__': {}, 'str': str})
    assert result == expected and all(type(value) is str for value in result)
    print(filename + ' ActionMap OK')
