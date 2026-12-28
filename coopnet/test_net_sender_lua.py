"""net.lua (experimental 4 players): a from|<peer>| line from coopnet becomes
msg.from, the fields stay as they were, and net.send_to writes to|<peer>|."""
import os

import pytest

lupa = pytest.importorskip("lupa")
SCRIPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mod", "CoopSync", "Scripts")


def _net(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    io = tmp_path / "ue4ss" / "Mods" / "CoopSync" / "io" / "main"
    io.mkdir(parents=True)
    lua = lupa.LuaRuntime(unpack_returned_tuples=True)
    src = open(os.path.join(SCRIPTS, "net.lua"), encoding="utf-8").read()
    loader = lua.eval("(function(src) local M = load(src, 'net')() M.init('main') return M end)")
    return lua, loader(src), io


def test_from_prefix_is_taken_off_and_kept_as_from(tmp_path, monkeypatch):
    lua, net, io = _net(tmp_path, monkeypatch)
    with open(io / "in.log", "a", encoding="utf-8") as f:
        f.write("from|76561190000000001|door|2|A\n")
        f.write("from|lan:10.0.0.2:47020|pos|3|1|2|3\n")
        f.write("hello|4|Bertil\n")
    got = lua.eval("""(function(M)
        local out = {}
        for _, m in ipairs(M.receive()) do
            out[#out + 1] = table.concat({m[1], m[2], tostring(m.from or "-"), tostring(#m)}, ",")
            if m[1] == "door" then out[#out + 1] = "a=" .. m[3] end
        end
        return table.concat(out, ";")
    end)""")(net)
    # The sender is not a field: #m is the same as before, and msg[3] is still
    # the first value ("A"), not the peer.
    assert got == "door,2,76561190000000001,3;a=A;pos,3,lan:10.0.0.2:47020,5;hello,4,-,3"


def test_send_to_goes_to_one_peer_and_no_peer_is_a_normal_send(tmp_path, monkeypatch):
    lua, net, io = _net(tmp_path, monkeypatch)
    lua.eval("""(function(M)
        M.send_to("76561190000000001", "welcome", "0.4", "Host")
        M.send_to(nil, "opts", "x=1")
        M.send_to("", "pname", "Anna")
        return true
    end)""")(net)
    out = (io / "out.log").read_text(encoding="utf-8").splitlines()
    assert out == [
        "to|76561190000000001|welcome|1|0.4|Host",
        "opts|2|x=1",
        "pname|3|Anna",
    ]
