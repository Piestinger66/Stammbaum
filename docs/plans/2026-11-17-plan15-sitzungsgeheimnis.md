# Plan 15: Sitzungsgeheimnis für die lokale API (Security F1/F7)

Stand: 2026-11-17 · **FERTIG** (Tranchen A–E; echtes Fenster vom Nutzer bestätigt)

## Problem

Die API lauscht auf 127.0.0.1 und hat keine Anmeldung. Jeder lokale Prozess – auch unter einem
anderen Windows-Konto – kann mit `curl` alles lesen (`GET /api/export/gedcom?anonymize_living=false`)
und ändern (Wiederherstellen, Löschen). Der Datenordner selbst wäre für ihn nicht lesbar
(Claude-Security-Bericht 2026-11-15, Befunde F1 und F7). F2 (Pflicht-Header `X-Stammbaum`) ist
erledigt (280bb38) und schützt nur gegen fremde Webseiten, nicht gegen lokale Prozesse.

## Entscheidungen

1. **Sitzungs-Cookie** (Nutzerwahl). Bei jedem Serverstart ein Geheimnis
   `secrets.token_urlsafe(32)`. `GET /api/session?token=…` prüft es (`secrets.compare_digest`),
   setzt ein Cookie (HttpOnly, SameSite=Strict, Path=/, ohne Ablauf = nur diese Sitzung) und
   leitet per 303 auf `/` um – das Geheimnis verschwindet aus der Adresszeile.
   Verworfen: Fragment + Header (alle 14 `<img>`/`<image>`-Stellen müssten auf Blob-Laden
   umgebaut werden), Token in jeder URL (landet in Adressen, Exporten).
2. **Geschützt:** jede `/api`-Anfrage ohne gültiges Cookie → 401 (`code: "no_session"`).
   Ausgenommen nur `/api/session` und `/api/health`. Das statische Frontend bleibt offen (enthält
   keine Daten). Prüfung als Middleware neben `LocalOriginMiddleware` (security.py).
3. **Fenster:** window.py öffnet `http://127.0.0.1:<port>/api/session?token=…` statt `/`.
   WebView2 hat einen eigenen Cookie-Speicher – dass Cookies auf localhost nicht an den Port
   gebunden sind, spielt dort keine Rolle.
4. **Entwicklung/Vorschau ohne Fenster** (Nutzerwahl): Der Server schreibt die Anmelde-Adresse
   beim Start nach `<Datenordner>/sitzung.url` (Wurzel-Datenordner, nicht je Baum) und
   überschreibt sie bei jedem Start. Nur das eigene Windows-Konto kann sie lesen – genau die
   Schutzgrenze. Kein Abschalt-Schalter. Vite: `http://localhost:5173/api/session?token=…`
   (Proxy reicht `/api` durch, Cookie gilt dann für localhost).
   Bekanntes Restrisiko nur im Browser-Modus: Ein fremder Server auf einem anderen
   localhost-Port bekäme das Cookie mitgeschickt, wenn man ihn im selben Browser besucht.
   **Härtung 2026-11-18:** Im Cookie steht nicht mehr das Geheimnis, sondern eine eigene
   zufällige Sitzungs-ID je Anmeldung (`SessionStore` in security.py, nur im Arbeitsspeicher).
   Ein mitgeschicktes Cookie erlaubt damit weiterhin API-Zugriff bis Programmende, aber keine
   neuen Anmeldungen; das Geheimnis selbst wird nie als Cookie angenommen.
5. **Tests:** gemeinsamer Helfer, der für einen `TestClient` einmal `/api/session` aufruft
   (TestClient behält Cookies); alle bisherigen `TestClient(...)`-Stellen nutzen ihn.

## Tranchen

- **C – Backend:** Geheimnis in `create_app` (bzw. `app.state`), `/api/session`, Middleware,
  `sitzung.url` schreiben, Tests (401 ohne Cookie, falsches Token, Cookie-Attribute, Health
  offen, Fotos mit Cookie). Commit.
- **D – Fenster + Frontend:** window.py-Start-URL, Launcher prüfen, Frontend bei 401 verständliche
  Meldung („Bitte Stammbaum neu starten“), Browser-Prüfung über `sitzung.url`, echter
  Fenster-Test durch den Nutzer. Commit.
- **E – Doku:** design.md (Sicherheitsabschnitt), README (Entwicklung: Anmelde-Adresse),
  Security-Bericht abschließen, ROADMAP. Commit.
