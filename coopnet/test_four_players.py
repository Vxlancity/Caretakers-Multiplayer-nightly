"""Experimental 4 players (option experimental_4players): the transport takes up to
3 guests on the host instead of 1. With the option off nothing changes: the extra
player is told the game is full (upstream fix for the third player)."""
import ctypes
import time

import coopnet
import lan
import steam


class FakeDll:
    def __init__(self):
        self.inbox, self.sent, self.keep = [], [], []

    def SteamAPI_ISteamNetworkingMessages_ReceiveMessagesOnChannel(self, msgs, channel, buf, limit):
        got, self.inbox = self.inbox, []
        for i, (sender, data) in enumerate(got):
            raw = ctypes.create_string_buffer(data)
            m = steam.NetMessage(ctypes.addressof(raw), len(data), 0, steam.Identity.of(sender))
            self.keep.append((raw, m))
            buf[i] = ctypes.pointer(m)
        return len(got)

    def SteamAPI_SteamNetworkingMessage_t_Release(self, m):
        pass

    def SteamAPI_ISteamNetworkingMessages_SendMessageToUser(self, msgs, ident, data, size, flags, channel):
        self.sent.append((ident._obj.steam_id, data, channel))


def _link():
    link = steam.SteamLink.__new__(steam.SteamLink)
    link.dll, link.msgs, link.peer, link.peer_heard, link.events = FakeDll(), None, None, 0, []
    link.buf = (ctypes.POINTER(steam.NetMessage) * 64)()
    return link


def test_third_player_is_told_the_game_is_full(monkeypatch):
    """Default (option off): 1 guest; the next one gets full|0."""
    link = _link()
    link.dll.inbox = [(1, b"hello|1")]
    assert link.receive() == [b"hello|1"]
    link.dll.inbox = [(2, b"hello|1"), (2, b"pos|2"), (1, b"pos|2")]
    assert link.receive() == [b"pos|2"]
    assert (link.peer, link.dll.sent) == (1, [(2, b"full|0", 0)])

    monkeypatch.setattr(steam, "PEER_QUIET", -1)
    link.dll.inbox = [(2, b"hello|3")]
    assert link.receive() == [b"hello|3"]
    assert (link.peer, len(link.dll.sent)) == (2, 1)


def test_experimental_four_players_admits_three_guests():
    link = _link()
    link.set_max_guests(3)
    assert link.max_guests == 3
    link.dll.inbox = [(1, b"hello|1"), (2, b"hello|1"), (3, b"hello|1")]
    assert link.receive() == [b"hello|1", b"hello|1", b"hello|1"]
    assert link.guest_count() == 3 and link.peer == 1
    assert [e for e in link.events if b"|peer|" in e] == [b"steam|0|peer|1", b"steam|0|peer|2", b"steam|0|peer|3"]
    # A fifth player (the 4th guest) is told the game is full.
    link.dll.inbox = [(4, b"hello|1"), (4, b"pos|2")]
    assert link.receive() == []
    assert link.dll.sent == [(4, b"full|0", 0)]
    assert link.guest_count() == 3
    # Host messages go to every guest; send_to goes to one guest only.
    link.dll.sent.clear()
    link.send(b"pos|9")
    assert sorted(s for s, _, _ in link.dll.sent) == [1, 2, 3]
    link.dll.sent.clear()
    link.send_to(2, b"file|1|0")
    assert link.dll.sent == [(2, b"file|1|0", 0)]
    # A guest that went quiet (restarted) makes room for a new one.
    link.peers[3] = time.monotonic() - steam.PEER_QUIET - 1
    link.dll.sent.clear()
    link.dll.inbox = [(4, b"hello|2")]
    assert link.receive() == [b"hello|2"]
    assert sorted(link.peers) == [1, 2, 4] and link.dll.sent == []


def test_lan_experimental_four_players():
    host = lan.LanLink(game_port=47240, listen_port=47251, announce_to=("127.0.0.1", 47252))
    guests = [lan.LanLink(game_port=0, listen_port=47252 + i, announce_to=("127.0.0.1", 47251)) for i in range(4)]
    try:
        host.host("w", "H", "0.4")
        host.set_max_guests(3)
        for g in guests[:3]:
            g.join("127.0.0.1:47240")
            g.send(b"hello|1")
        end = time.monotonic() + 5
        while time.monotonic() < end and host.guest_count() < 3:
            host.receive()
            time.sleep(0.01)
        assert host.guest_count() == 3
        guests[3].join("127.0.0.1:47240")
        guests[3].send(b"hello|1")
        end = time.monotonic() + 5
        got = []
        while time.monotonic() < end and not got:
            host.receive()
            got = guests[3].receive()
        assert got == [b"full|0"]
        assert host.guest_count() == 3
        host.send(b"pos|1")
        assert all(g.receive() == [b"pos|1"] for g in guests[:3])
        # Default mode again: one guest only.
        host.set_max_guests(1)
        host.peers = {}
        for g in guests[:2]:
            g.send(b"hello|2")
        end = time.monotonic() + 5
        while time.monotonic() < end and host.guest_count() < 1:
            host.receive()
            time.sleep(0.01)
        assert host.guest_count() == 1
    finally:
        for l in [host] + guests:
            l.close()


class FakeLink:
    """Enough of a link for the Bridge: peers, targeted sends and the slot limit."""

    def __init__(self):
        self.max_guests = 1
        self.inbox, self.sent, self.sent_to, self.events = [], [], [], []

    def set_max_guests(self, n):
        self.max_guests = n

    def send(self, data, reliable=True):
        self.sent.append(data)

    def send_to(self, peer, data, reliable=True):
        self.sent_to.append((peer, data))

    def receive(self):
        out, self.inbox = [p for _, p in self.inbox], []
        return out

    def receive_from(self):
        out, self.inbox = self.inbox, []
        return out

    def receive_q(self):
        return []

    def tick(self):
        pass

    def take_events(self):
        ev, self.events = self.events, []
        return ev

    def peer_id(self):
        return None

    def hello_lines(self):
        return []


def _bridge(tmp_path, link):
    io = tmp_path / "ue4ss" / "Mods" / "CoopSync" / "io" / "main"
    io.mkdir(parents=True)
    b = coopnet.Bridge(str(io), link, str(tmp_path / "save"))
    b.mouse_down = lambda: False
    return b


def _lua(bridge, line):
    with open(bridge.out_path, "ab") as f:
        f.write(line.encode("utf-8") + b"\n")


def _in(bridge):
    return open(bridge.in_path, "rb").read().decode("utf-8")


def test_bridge_slots_and_world_save_go_to_the_new_guest(tmp_path):
    link = FakeLink()
    b = _bridge(tmp_path, link)
    # Default: no slots command yet, one guest.
    assert (b.max_guests, link.max_guests) == (1, 1)

    # The mod turns the experimental option on (lobby.lua: steam|slots|4).
    _lua(b, "steam|1|slots|4")
    b.step()
    assert (b.max_guests, link.max_guests) == (3, 3)

    # Two guests say hello; the latest is the one a world save is for.
    link.inbox = [("g2", b"hello|1"), ("g3", b"hello|1")]
    b.step()
    assert "hello|1" in _in(b) and b.last_hello_peer == "g3"

    save = tmp_path / "w.sav"
    save.write_bytes(b"world" * 1000)
    _lua(b, f"sendfile|2|{save}|_klient.sav")
    b.step()
    assert link.sent_to and all(peer == "g3" and data.startswith(b"file|") for peer, data in link.sent_to)
    assert not any(data.startswith(b"file|") for data in link.sent)

    # Ordinary game traffic still goes to every guest (broadcast).
    _lua(b, "pos|3|1|2|3")
    b.step()
    assert link.sent == [b"pos|3|1|2|3"]

    # Back to 2 players, and leaving resets the link to one guest.
    _lua(b, "steam|4|slots|2")
    b.step()
    assert (b.max_guests, link.max_guests) == (1, 1)
    _lua(b, "steam|5|slots|4")
    b.step()
    b.leave()
    assert (b.max_guests, link.max_guests) == (1, 1)


def test_bridge_guest_messages_carry_the_sender_id(tmp_path):
    """With the 4-player option on, the mod sees which guest sent each line.
    Default (2 players): the lines are as before, with no sender."""
    link = FakeLink()
    b = _bridge(tmp_path, link)
    link.inbox = [("g1", b"door|1|x")]
    b.step()
    assert _in(b) == "door|1|x\n"
    open(b.in_path, "wb").close()

    _lua(b, "steam|1|slots|4")
    b.step()
    link.inbox = [("g2", b"hello|1"), ("g2", b"door|2|A"), ("g3", b"hello|1"), ("g3", b"door|3|B")]
    b.step()
    assert _in(b) == "from|g2|hello|1\nfrom|g2|door|2|A\nfrom|g3|hello|1\nfrom|g3|door|3|B\n"
    assert b.last_hello_peer == "g3"

    # A LAN guest's sender is its address.
    link.inbox = [(('10.0.0.2', 47020), b"pos|4|1|2|3")]
    b.step()
    assert _in(b).endswith("from|lan:10.0.0.2:47020|pos|4|1|2|3\n")

    # net.send_to(peer, ...) from the mod goes to that guest only; a LAN
    # address goes back to the link as (ip, port).
    _lua(b, "to|g2|welcome|5|0.4|Host")
    _lua(b, "to|lan:10.0.0.2:47020|pong|6|1")
    b.step()
    assert link.sent_to == [("g2", b"welcome|5|0.4|Host"), (('10.0.0.2', 47020), b"pong|6|1")]
    assert link.sent == []
    # A to| line with no usable peer goes nowhere.
    _lua(b, "to||welcome|7|x")
    b.step()
    assert len(link.sent_to) == 2 and link.sent == []
