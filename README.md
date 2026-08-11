# Monopoly Game

A Python/Tkinter Monopoly game with two play modes.

## Play in a browser

The complete local hot-seat game is also available as a static browser edition in [`web/`](web/). It requires no backend and saves automatically in the browser's local storage.

To preview it locally:

```bash
python3 -m http.server 8000 --directory web
```

Then open `http://localhost:8000`.

### Publish with GitHub Pages

The [Pages workflow](.github/workflows/pages.yml) deploys the `web/` directory whenever browser files are pushed to `master`.

1. Push the repository changes to GitHub.
2. Open **Settings → Pages** in the GitHub repository.
3. Under **Build and deployment**, choose **GitHub Actions** as the source.
4. Run **Deploy browser game to GitHub Pages** under the repository's **Actions** tab, or push another browser change.

For this repository, the expected public address is `https://devanujpatel.github.io/Monopoly-Game/`.

## Local multiplayer (recommended)

Play with 2–4 people sharing one computer. No server or extra packages are needed:

```bash
python3 local_game.py
```

Players take turns using the same window. Press **Space** to roll and **Enter** to end a completed turn, or use the on-screen controls.

Dice are rendered graphically and tumble through an animation before settling on the roll used by the game.

Each player can choose a color and a distinct classic-style piece: top hat, race car, Scottie dog, or battleship.

The local edition uses the U.S. board and dollar currency. It includes:

- Auctions for every property declined by the player who lands on it
- Trades containing cash and any number of properties from either player
- Property mortgages and 110% unmortgage costs
- Even house/hotel building and selling across complete color groups
- Title-deed rent schedules, railroad and utility rent, taxes, cards, jail, bankruptcy, and win detection
- Consecutive doubles, extra rolls, three-doubles jail, and three-turn jail attempts
- Retained Get Out of Jail Free cards from both Chance and Community Chest

Use **Manage properties** to see each property's house/hotel cost, mortgage, unmortgage, build, or sell—including while raising money for a purchase or debt. Use **Propose trade** to assemble a cash and multi-property offer for another player to accept or decline.

While in Jail, a player may pay $50, use a retained jail-free card, or try to roll doubles. A third failed doubles attempt releases the player automatically and moves them by that roll.

The local game autosaves to `monopoly_autosave.json` after every state change and when the window closes. Use **Resume saved game** on the setup screen to continue. Starting a new game replaces the previous autosave; choosing **New game** from an active game deletes it.

## Experimental network mode

The original socket-based prototype is still available. Start `server.py`, then open one `client.py` process per player. This mode is unfinished and is kept for development/reference.
