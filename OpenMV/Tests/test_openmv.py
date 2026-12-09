import ast
from pathlib import Path

source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
tree = ast.parse(source)
names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
assert {"load_templates", "match_patch", "handle_command", "glyph_candidates", "select_glyph"} <= names
loops = [n for n in tree.body if isinstance(n, ast.While)]
assert len(loops) == 1, "Camera capture/command loop is missing"
calls = {n.func.id for n in ast.walk(loops[0]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
assert {"receive_line", "handle_command", "select_glyph"} <= calls
functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ("receive_line", "pixel_is_white")]
namespace = {"rx_buffers": {"uart": ""}, "rx_dropping": {"uart": False}}
exec(compile(ast.Module(body=functions, type_ignores=[]), "camera_functions", "exec"), namespace)
class Port:
    def __init__(self, data): self.data = bytearray(data)
    def any(self): return len(self.data)
    def read(self, count):
        data = bytes(self.data[:count]); del self.data[:count]; return data
port = Port(b"STOP\nMODE,TOP\nREAD,7\n")
receive = namespace["receive_line"]
assert [receive(port, "uart") for _ in range(3)] == ["STOP", "MODE,TOP", "READ,7"]
assert receive(port, "uart") is None
port.data.extend(b"READ,")
assert receive(port, "uart") is None
port.data.extend(b"8\n")
assert receive(port, "uart") == "READ,8"
white = namespace["pixel_is_white"]
assert not white((0, 0, 0))
assert white((255, 255, 255))
assert not white(0)
assert white(255)
print("PASS: OpenMV batched/partial lines, RGB tuple black/white, syntax")

