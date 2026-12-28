# Caretakers Multiplayer: nightly builds

The newest builds of [Caretakers Multiplayer](https://github.com/Bemno/Caretakers-Multiplayer), the co-op mod for The Last Caretaker, for testers. They can have more bugs than the stable version, which comes out about once a week.

**Get them in the game:** Multiplayer > Options > Updates > Nightly. Choose Stable there to go back.

**Or by hand:** download the installer from the [latest release](https://github.com/Bemno/Caretakers-Multiplayer-nightly/releases/latest).

Both players need the same version. `0.2.98-n3` is the third nightly on the way to 0.2.98.

Found a bug? Press Esc in the game and choose *Report a multiplayer bug*, or write on [Discord](https://discord.gg/X2AnHgQB2X).

## Experimental: 4 players (this fork)

This fork can open a session for 4 players (host and 3 guests). It is **off by default**.

- **Host:** Multiplayer > Options > *Experimental: 4 players* > *4 players on (experimental)*. Then host as usual.
- **Guests:** join the same way as before. All players need the same version.
- Only the connection, the player limit and the world transfer to each guest are made for more than one guest. Most of the in-game sync is still written for 2 players, so with 3 or 4 players things can be missing or wrong in the other games. Use it for testing only.
- With the option on, a line from a guest carries who sent it (from the network into the mod as `msg.from`), and the host answers a guest that joins directly instead of to all guests. The host's game still keeps one "other player", so the in-game state is not yet kept apart for each guest.
- **Off (default):** the mod works exactly as before, for 2 players. A player without a free place sees that the game is full.

The source here is a copy, replaced with every nightly. Pull requests go to the [main repo](https://github.com/Bemno/Caretakers-Multiplayer).
