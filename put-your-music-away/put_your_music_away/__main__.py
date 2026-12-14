"""`python -m put_your_music_away` opens the window; add --cli for the terminal."""
import sys

if "--cli" in sys.argv:
    from .cli import main
else:
    from .gui import main

main()
