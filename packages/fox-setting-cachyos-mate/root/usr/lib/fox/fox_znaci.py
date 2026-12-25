# Кой знак (символна икона от Adwaita) се гравира в стъклото за всеки вид папка
ZNACI = {
    "folder": None, "inode-directory": None, "folder-blue": None, "folder-green": None,
    "folder-documents": "folder-documents-symbolic", "folder-text": "text-x-generic-symbolic",
    "folder-txt": "text-x-generic-symbolic", "folder-books": "accessories-dictionary-symbolic",
    "folder-pictures": "folder-pictures-symbolic", "folder-image-people": "system-users-symbolic",
    "folder-images": "folder-pictures-symbolic", "folder-music": "folder-music-symbolic",
    "folder-sound": "audio-x-generic-symbolic", "folder-videos": "folder-videos-symbolic",
    "folder-video-alt": "folder-videos-symbolic", "folder-download": "folder-download-symbolic",
    "folder-projects": "folder-projects-symbolic", "folder-development": "utilities-terminal-symbolic",
    "folder-script": "utilities-terminal-symbolic", "folder-html": "web-browser-symbolic",
    "folder-java": "utilities-terminal-symbolic", "folder-go": "utilities-terminal-symbolic",
    "folder-templates": "folder-templates-symbolic", "folder-public": "folder-publicshare-symbolic",
    "folder-publicshare": "folder-publicshare-symbolic", "folder-home": "user-home-symbolic",
    "user-home": "user-home-symbolic", "user-desktop": "user-desktop-symbolic",
    "folder-favorites": "starred-symbolic", "folder-bookmark": "user-bookmarks-symbolic",
    "folder-important": "emblem-important-symbolic", "folder-recent": "document-open-recent-symbolic",
    "folder-temp": "document-open-recent-symbolic", "folder-backup": "document-save-symbolic",
    "folder-locked": "changes-prevent-symbolic", "folder-unlocked": "changes-allow-symbolic",
    "folder-private": "changes-prevent-symbolic", "folder-encrypted": "changes-prevent-symbolic",
    "folder-tar": "package-x-generic-symbolic", "folder-cd": "media-optical-symbolic",
    "folder-print": "printer-symbolic", "folder-3dprint": "printer-symbolic",
    "folder-games": "applications-games-symbolic", "folder-steam": "applications-games-symbolic",
    "folder-wine": "applications-system-symbolic", "folder-vbox": "computer-symbolic",
    "folder-android": "phone-symbolic", "folder-linux": "computer-symbolic",
    "folder-system": "emblem-system-symbolic", "folder-root": "emblem-system-symbolic",
    "folder-applications": "view-app-grid-symbolic", "folder-arduino": "applications-engineering-symbolic",
    "folder-mail": "mail-unread-symbolic", "folder-mail-cloud": "mail-unread-symbolic",
    "folder-cloud": "weather-overcast-symbolic", "folder-onedrive": "weather-overcast-symbolic",
    "folder-dropbox": "weather-overcast-symbolic", "folder-google-drive": "weather-overcast-symbolic",
    "folder-mega": "weather-overcast-symbolic", "folder-nextcloud": "weather-overcast-symbolic",
    "folder-owncloud": "weather-overcast-symbolic", "folder-pcloud": "weather-overcast-symbolic",
    "folder-yandex-disk": "weather-overcast-symbolic", "folder-sync": "view-refresh-symbolic",
    "folder-syncthing": "view-refresh-symbolic", "folder-network": "network-workgroup-symbolic",
    "folder-remote": "folder-remote-symbolic", "folder-remote-smb": "network-server-symbolic",
    "folder-remote-ssh": "network-server-symbolic", "folder-remote-ftp": "network-server-symbolic",
    "folder-git": "emblem-shared-symbolic", "folder-github": "emblem-shared-symbolic",
    "folder-gitlab": "emblem-shared-symbolic", "folder-torrent": "folder-download-symbolic",
    "folder-saved-search": "folder-saved-search-symbolic", "folder-activities": "view-app-grid-symbolic",
    "folder-visiting": "system-users-symbolic",
}
NOSHTNO = ((44, 62, 110), (16, 22, 48), (120, 140, 200), (40, 56, 112))


def cvetove(hex_):
    """Цветовете на гърба и стъклото от един цвят (#rrggbb); празно = Нощно синьо."""
    if not hex_:
        return NOSHTNO
    c = tuple(int(hex_.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    sm = lambda k: tuple(max(0, min(255, int(x * k))) for x in c)
    svetlo = tuple(min(255, int(x + (255 - x) * 0.35)) for x in c)
    return sm(0.80), sm(0.32), svetlo, sm(0.85)

# „Родни цветове“ — всеки вид папка има свой цвят (като в Kora); обикновената е Нощно синьо
RODNI = {
    "folder-videos": "#c62828", "folder-video-alt": "#c62828",
    "folder-documents": "#e06a00", "folder-text": "#e06a00", "folder-txt": "#e06a00", "folder-books": "#8d5a2b",
    "folder-pictures": "#c9a227", "folder-images": "#c9a227", "folder-image-people": "#c9a227",
    "folder-music": "#c2185b", "folder-sound": "#c2185b",
    "folder-templates": "#00897b", "folder-download": "#5e35b1", "folder-torrent": "#5e35b1",
    "folder-publicshare": "#2e7d32", "folder-public": "#2e7d32",
    "folder-games": "#6a1b9a", "folder-steam": "#6a1b9a", "folder-mail": "#7cb342",
    "folder-important": "#c62828", "folder-favorites": "#c9a227",
}
