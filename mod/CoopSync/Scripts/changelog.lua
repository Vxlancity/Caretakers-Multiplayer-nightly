return [[
0.2.99-n8 — 2026-12-28

An experimental option for 4 players, off by default, a "game is full" message for a player without a place, and messages from a guest now say which guest sent them. All players need the same version.

- New (experimental): Multiplayer > Options > Experimental: 4 players. The host can open the session for 4 players (host and 3 guests). The connection, the player limit and the world transfer to each guest work for the extra guests; most of the in-game sync is still written for 2 players and the host's game keeps one "other player", so with 3 or 4 players things can be missing or wrong in the other games. Not yet tested in the real game with 3 or 4 players. Off by default: with it off, nothing changes and the game stays for 2 players. The host chooses; all players need the same version
- New (experimental): with the option on, a message from a guest now says which guest sent it (`msg.from` in the mod), so the host can tell the guests apart. The host answers a guest that joins directly instead of all guests
- New: a player who cannot get in because the host has no free place now sees "The game is full. Waiting for a free place…" instead of "Joining…" forever
- Fork note: this is Vxlancity's fork of the nightly. The 4-player option is experimental and is not in Bemno's repository
]]
