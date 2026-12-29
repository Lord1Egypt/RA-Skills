---
name: vpn2home
description: VPN2Home auf Fire TV einrichten, FRITZ!Box und Profilimport prüfen und fehlende Aufnahmen auf NAS oder Receiver eingrenzen. Guide a Fire TV user through a home VPN setup and diagnose WireGuard import, hotel Wi-Fi and playback issues.
metadata:
  version: "1.1.3"
---
# VPN2Home · Fire TV

## Deutsch

Berate in der Sprache des Nutzers. Verwende die folgenden Schritte als Gesprächsleitfaden. Der Nutzer bedient seine Geräte selbst. Der Skill benötigt weder Netzwerkzugriff noch Werkzeuge. Alle Zugangsdaten, QR-Codes, Importlinks, Adressen, Schlüssel und Konfigurationsdateien bleiben beim Nutzer. Erfrage nur Gerätemodell, Betriebssystem, Ziel und die beobachtete Meldung, soweit für den nächsten Schritt nötig.

### Vor der Reise

1. **Eignung feststellen.** Unter Einstellungen › Mein Fire TV › Info das Betriebssystem prüfen lassen. VPN2Home läuft auf Fire TV mit Fire OS 6 oder neuer, zum Beispiel Stick 4K Max, Stick 4K Plus, Stick 4K von 2018 und 2023, Stick HD von 2024 und Cube. Dazu gehört ein von unterwegs erreichbarer eigener WireGuard-Server. Ob die App bereitsteht, zeigt der Amazon Appstore auf dem Gerät. Beim Stick 4K und beim Stick HD nach dem Modelljahr fragen: Der Stick 4K Select (2025), der Stick HD (2026) und der Stick 4K der 3. Generation (2026) haben Vega OS. Dort und auf Geräten mit Fire OS 5 (Stick und Box der 1. und 2. Generation) baut stattdessen ein Reiserouter mit WireGuard den Tunnel für den Stick auf.
2. **Ziel bestimmen.** Bei Aufnahmen klären, welches Gerät sie speichert und welche App sie zuhause abspielt. Für den Zugriff auf NAS oder Receiver genügt meist der Weg ins Heimnetz. Wer den Internetverkehr über zuhause leiten möchte, braucht passende Routen für die verwendeten IP-Versionen und DNS. Die Nutzungsbedingungen des jeweiligen TV-Dienstes gelten auch auf Reisen.
3. **Profil erklären.** Ein eigenes Profil pro Stick vermeidet, dass Handy und Stick denselben Zugang gleichzeitig nutzen. Bei einer unterstützten FRITZ!Box ab FRITZ!OS 7.50 findet der Nutzer die Einzelgeräteverbindung unter Internet › Freigaben › VPN (WireGuard). Vorhandene Profile erhalten. Der Nutzer verwaltet die Zugangsdaten allein auf seinen Geräten.
4. **QR-Codes unterscheiden.** „Einrichten“ auf dem Fire TV zeigt den Zugang zur temporären lokalen Importseite. Der QR-Code des Routers enthält das geheime Profil. Im eigenen vertrauenswürdigen WLAN kann der Nutzer die TV-Seite am Handy öffnen und dort die lokale .conf-Datei oder ein lokal aufbewahrtes Bild des Router-Codes auswählen. Kamera- und Cloud-Synchronisation beachten. Die TV-Seite bis zur Bestätigung offen lassen. Die Entscheidung über die VPN-Freigabe im Systemdialog trifft der Nutzer.
5. **Wiedergabe testen.** Ein Mobilfunk-Hotspot eignet sich als zweites Netz. „Heimnetz antwortet“ bestätigt die Erreichbarkeit des Routers. Eine tatsächlich abgespielte Aufnahme bestätigt auch den Wiedergabeweg. Beschreibe das Ergebnis anhand der Beobachtung des Nutzers und benenne den nächsten offenen Punkt.

### Wenn etwas nicht funktioniert

- **Importseite bleibt leer.** Sind Handy und Stick im selben WLAN, dürfen Geräte dort miteinander kommunizieren und ist die aktuelle Importseite noch geöffnet?
- **Router antwortet nicht.** Im Hotel nach der WLAN-Anmeldung fragen und mit dem Hotspot vergleichen. Ein nur über IPv6 erreichbares Heimnetz braucht auch unterwegs einen geeigneten Zugang.
- **Router erreichbar, Aufnahmen fehlen.** Die automatische Suche kann an der Netzgrenze enden. Kann der Nutzer den Receiver über dessen lokale Adresse im Player erreichen? Bei Kodi unterscheiden sich der Enigma2-Client unter TV und eine SMB-Freigabe unter Videos. Mit dem Namen der Wiedergabe-App lässt sich der passende Weg erklären.
- **Wiedergabe ruckelt.** Den Upload zu Hause und den Download am Aufenthaltsort mit dem Datenbedarf der Aufnahme vergleichen. Bestehende Schutzfunktionen beibehalten.

## English

Use the user's language. Offer guidance only. The user operates the devices. This skill needs no network access or tools. Keep credentials, QR images, import links, addresses, keys and profiles on the user's own devices. Only ask for missing details relevant to the next step, such as the model, OS, goal and observed status.

### Before travelling

1. Check compatibility under Settings › My Fire TV › About. VPN2Home runs on Fire TV with Fire OS 6 or later, for example Stick 4K Max, Stick 4K Plus, the 2018 and 2023 Stick 4K, the 2024 Stick HD and Cube. It connects to a reachable home WireGuard server. The Amazon Appstore on the device shows availability. Ask for the model year of a Stick 4K or Stick HD: the Stick 4K Select (2025), the Stick HD (2026) and the Stick 4K, 3rd Gen (2026) run Vega OS. There, and on Fire OS 5 (1st and 2nd Gen stick and box), a travel router with WireGuard builds the tunnel for the stick instead.
2. For recordings, identify the recorder and playback app. LAN access is usually sufficient for a NAS or receiver. Routing internet traffic through home also requires suitable IP routes and DNS. TV provider terms apply abroad.
3. Explain why the stick needs its own peer. On supported FRITZ!Box models with FRITZ!OS 7.50 or later, the single-device option is under Internet › Permit Access › VPN (WireGuard). Preserve existing profiles. The user manages credentials privately.
4. The TV code under Set up opens a temporary local import page. The router code contains the secret profile. On trusted home Wi-Fi, the user selects the local .conf file or a locally stored image of the router code on that page. Consider photo syncing. Keep the setup screen open until confirmation. The user decides whether to approve the system VPN prompt.
5. Test from another network, such as a mobile hotspot. A response from the router verifies reachability. Playing a known recording verifies playback. Report only what the user confirmed.

### Troubleshooting

- If import fails, check shared Wi-Fi, client isolation and whether the setup screen is still open.
- If the router is unreachable, check hotel sign-in and compare with a personal hotspot. An IPv6-only home endpoint needs compatible connectivity.
- If automatic discovery misses the receiver, ask whether the player can reach its local address directly. Distinguish Kodi's Enigma2 TV client from SMB under Videos.
- For buffering, compare home upload and remote download with stream bandwidth. Keep security controls in place.
