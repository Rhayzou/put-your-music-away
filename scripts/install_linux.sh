#!/bin/bash
# Install Put Your Music Away for the current user (Linux): private Python
# environment, application menu entry and, on GNOME, a dock icon.
set -e
project="$(cd "$(dirname "$0")/.." && pwd)"

[ -x "$project/.venv/bin/python" ] || python3 -m venv "$project/.venv"
"$project/.venv/bin/pip" install -q -r "$project/requirements.txt"

menu="$HOME/.local/share/applications"
mkdir -p "$menu"
cat > "$menu/put-your-music-away.desktop" <<END
[Desktop Entry]
Type=Application
Name=Put Your Music Away
Comment=Sort FLAC and MP3 files by artist and album
Comment[fr]=Range les fichiers FLAC et MP3 par artiste et album
Exec="$project/.venv/bin/python" -m put_your_music_away
Path=$project
Icon=$project/assets/icon.svg
Terminal=false
Categories=AudioVideo;Audio;
StartupWMClass=put-your-music-away
END

# Remove the shortcuts of older versions
rm -f "$menu/music-sorter.desktop"
rm -f "$menu/trier-musique.desktop"
old_copy="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")/trier-musique.desktop"
rm -f "$old_copy"

if favorites="$(gsettings get org.gnome.shell favorite-apps 2>/dev/null)"; then
    favorites="${favorites//trier-musique.desktop/put-your-music-away.desktop}"
    favorites="${favorites//music-sorter.desktop/put-your-music-away.desktop}"
    case "$favorites" in
        *"'put-your-music-away.desktop'"*) ;;
        "@as []" | "[]") favorites="['put-your-music-away.desktop']" ;;
        *) favorites="${favorites%]}, 'put-your-music-away.desktop']" ;;
    esac
    gsettings set org.gnome.shell favorite-apps "$favorites"
fi
echo "Done: look for “Put Your Music Away” in your applications."
