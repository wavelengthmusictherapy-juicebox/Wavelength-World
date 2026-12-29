# Wavelength World — local integration preview

Melodopolis is the player world; Therapesia is the overhead practitioner island. This is a new integration preview, not a replacement of the original published site. It preserves the recovered standalone games. No clinical records should be used.

The downloadable local package includes recovered original HTML; the public GitHub draft intentionally excludes original game assets and practitioner content pending publication review. The public source can run with empty `games/` and `private/` directories; the game catalog detects imported files.

## Run on PC or Mac

Requires Python 3.10+; no external packages. From this folder run `python server.py` (Windows) or `python3 server.py` (Mac). Open http://127.0.0.1:8765. Guest access works immediately. To enable therapist login, set `WW_THERAPIST_EMAIL` and `WW_THERAPIST_PASSWORD` (at least 12 characters) in the environment before starting the server. Use a new, non-reused demonstration password. This creates a local account if it does not exist. Do not put passwords in scripts or Git. Delete the demo SQLite database only if you intend to reset demo accounts.

## Integration manifest

- Body Blast v28 — original HTML, included.
- Rock Band Revival v1.1 — original HTML, included; mobile-origin build requires additional desktop gameplay testing.
- Therapesia — recovered Resource Island Songbook Shores edition; title updated, protected by local server login. It is an older snapshot, not the private beta site; review embedded resources before publication.
- Boomwhack Attack v5 desktop and Piano Falls v3.12 score studio desktop — source exports blocked, not included. Place authorized exports in `games/boomwhack-attack.html` and `games/piano-falls.html`; the directory will recognize them.
- Original Meadow Town, Pass the Song, Rhythm Garden, Mindfulness Mountain and Clowning Around — source exports unavailable. Import into the corresponding game filename listed in `server.py`.

## Auth and safety

The server binds to loopback only. Passwords are salted scrypt hashes, random opaque sessions are stored as SHA-256 hashes, cookies are HttpOnly and SameSite=Strict, sessions expire after eight hours, login attempts are rate limited and mutations check origin. This is local HTTP: cookies do not have Secure; never expose it publicly. Existing standalone applications may use their own browser-local storage; it is not protected by the therapist login after download. No clinical data, private resource archives or shared notes have been imported. Do not deploy this server publicly. Production requires managed identity (e.g. Supabase Auth), HTTPS, reviewed RLS, account recovery, audit logging, privacy review and independent security testing. Original game assets/licensing and native Windows/macOS gameplay need review before release.
