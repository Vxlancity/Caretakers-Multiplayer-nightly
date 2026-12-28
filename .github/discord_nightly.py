"""Posts the nightly's CHANGELOG section in #changelog-nightly, whoever released it.

python .github/discord_nightly.py X.Y.Z-nK [--dry]
"""
import json, os, sys, urllib.request

from release_notes import REPO, changelog_section

LIMIT = 2000   # Discord refuses longer messages


def message(version, notes):
    summary, _, bullets = notes.replace("\r\n", "\n").partition("\n\n")
    head, link = f"**Nightly {version}** is out. {summary}", f"<https://github.com/{REPO}/releases/tag/v{version}>"
    text = f"{head}\n{bullets}".strip()
    room = LIMIT - len(link) - 1
    if len(text) > room:
        text = text[:room - 4].rsplit("\n", 1)[0] + "\n..."
    return f"{text}\n{link}"


def main(version, dry):
    text = message(version, changelog_section(version))
    if dry:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)
        return
    url = os.environ.get("NIGHTLY_WEBHOOK")
    if not url:
        sys.exit("The secret NIGHTLY_WEBHOOK is missing, nothing posted")
    body = json.dumps({"content": text, "allowed_mentions": {"parse": []}}).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Content-Type": "application/json", "User-Agent": "DiscordBot (https://github.com/Bemno/Caretakers-Multiplayer, 1.0)"})
    urllib.request.urlopen(req, timeout=30).close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], "--dry" in sys.argv)
