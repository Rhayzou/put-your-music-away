# Put Your Music Away

*[English version](README.md)*

Transforme un dossier de FLAC et de MP3 en vrac en une bibliothèque propre :

```
Artiste/
  Albums/
    Titre de l'album (2018)/
      01 - Morceau.flac
  EPs/
  Singles/
```

![Aperçu](assets/screenshot.png)

## Fonctions

- Aperçu de la destination de chaque fichier avant d'agir
- Utilise les tags, et Deezer pour distinguer albums, EPs et singles
- Copie (par défaut) ou déplacement, avec annulation des déplacements
- Réutilise les dossiers d'artistes et d'albums existants
- Les pochettes et livrets suivent leur album
- Recherche de doublons (mise à la corbeille, jamais de suppression définitive)
- Regroupe les albums coupés en deux par un featuring
- Thèmes clair et sombre, français et anglais

## ⚠️ Avant de commencer

Ce programme déplace des fichiers et peut modifier des tags. **Sauvegarde ta
musique** et essaie d'abord sur un petit dossier.

La recherche en ligne envoie les noms d'artistes, d'albums et de morceaux à
l'API publique de Deezer. Ce projet n'est pas affilié à Deezer.

## Installation

Il faut Python 3.11 ou plus récent.

**Linux**

```bash
./scripts/install_linux.sh
```

**Windows**

```bat
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m put_your_music_away
```

**macOS**

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m put_your_music_away
```

Développé sous Linux (Bazzite). Windows et macOS ne sont **pas encore testés à la
main** : les retours sont les bienvenus.

Une version terminal (copie seulement) existe : `python -m put_your_music_away --cli`.

## Limites

- Le résultat dépend de la qualité des tags.
- Les éditions standard et deluxe peuvent être confondues : vérifie l'aperçu.
- Annuler un regroupement de featurings remet les fichiers, mais garde le tag ajouté.

## Développement

```bash
pip install -r requirements-dev.txt
pytest
```

Le code et ses annotations sont en anglais. Il a été écrit avec l'aide d'une IA
(Claude).

## Licence

[GNU GPL v3 ou ultérieure](LICENSE) : tu peux utiliser, modifier et partager ce
programme ; les versions modifiées que tu distribues doivent rester open source
sous la même licence.
