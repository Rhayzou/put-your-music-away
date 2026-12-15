"""All the texts shown to the user, in English and French."""
import locale
import os

TEXTS = {
    # key: (English, French)
    "app_title": ("Put Your Music Away", "Put Your Music Away"),
    "subtitle": ("Your FLAC and MP3 files sorted by artist, with a preview first",
                 "Tes FLAC et MP3 rangés par artiste, avec un aperçu avant d'agir"),
    "source": ("Messy music", "Musique en vrac"),
    "destination": ("Sorted folder", "Dossier trié"),
    "browse": ("Browse…", "Parcourir…"),
    "search": ("Search an artist, album or title…",
               "Rechercher un artiste, un album, un titre…"),
    "welcome": ("1.  Choose the messy folder and the sorted folder\n\n"
                "2.  Click Analyse and check the preview\n\n"
                "3.  Copy or move the files",
                "1.  Choisis le dossier de musique en vrac et le dossier trié\n\n"
                "2.  Clique sur Analyser et vérifie l'aperçu\n\n"
                "3.  Copie ou déplace les fichiers"),
    "ready": ("Choose both folders, then click Analyse.",
              "Choisis les deux dossiers puis clique sur Analyser."),
    "analyse": ("Analyse", "Analyser"),
    "tools": ("Tools", "Outils"),
    "move_option": ("Move instead of copying", "Déplacer au lieu de copier"),
    "copy_button": ("Copy the files", "Copier les fichiers"),
    "move_button": ("Move the files", "Déplacer les fichiers"),
    "appearance": ("Appearance", "Apparence"),
    "theme": ("Theme", "Thème"),
    "color": ("Colour", "Couleur"),
    "language": ("Language", "Langue"),
    "dark": ("Dark", "Sombre"), "light": ("Light", "Clair"),
    "violet": ("Purple", "Violet"), "blue": ("Blue", "Bleu"),
    "green": ("Green", "Vert"), "pink": ("Pink", "Rose"),
    "orange": ("Orange", "Orange"),
    "artists": ("Artists", "Artistes"), "to_check": ("To check", "À vérifier"),

    "missing_folder": ("A folder is missing.", "Il manque un dossier."),
    "no_source": ("The music folder does not exist.",
                  "Le dossier de musique n'existe pas."),
    "same_folder": ("Choose a different folder for the sorted music.",
                    "Choisis un autre dossier pour la musique triée."),
    "analysing": ("Reading files and searching Deezer…",
                  "Lecture des fichiers et recherche sur Deezer…"),
    "analysis_done": ("{count} files found, {review} to check by hand.",
                      "{count} fichiers trouvés, dont {review} à vérifier à la main."),
    "warnings": ("{count} warning(s), last one: {last}",
                 "{count} alerte(s), dernière : {last}"),
    "error": ("Error: {error}", "Erreur : {error}"),
    "source_file": ("Original file: {path}", "Fichier d'origine : {path}"),
    "confirm": ("Confirm", "Confirmer"),
    "confirm_copy": ("Copy {count} files? The originals are not modified.",
                     "Copier {count} fichiers ? Les originaux ne sont pas modifiés."),
    "confirm_move": ("Move {count} files? They will leave their current folder "
                     "(you can undo this from Tools).",
                     "Déplacer {count} fichiers ? Ils quitteront leur dossier actuel "
                     "(annulable depuis Outils)."),
    "copying": ("Copying…", "Copie en cours…"),
    "moving": ("Moving…", "Déplacement en cours…"),
    "done": ("Done, {errors} error(s).", "Terminé, {errors} erreur(s)."),
    "errors": ("Errors", "Erreurs"),
    "wait": ("Wait for the current operation to finish before closing.",
             "Attends la fin de l'opération avant de fermer."),

    "undo": ("Undo the last move", "Annuler le dernier déplacement"),
    "undo_help": ("Put the files back where they were",
                  "Remet les fichiers à leur ancienne place"),
    "confirm_undo": ("Put the files of the last move back where they were?",
                     "Remettre les fichiers du dernier déplacement à leur ancienne place ?"),
    "undoing": ("Undoing…", "Annulation en cours…"),

    "find_duplicates": ("Find duplicates", "Chercher les doublons"),
    "duplicates_help": ("Find files present twice", "Trouve les fichiers en double"),
    "duplicates": ("Duplicates", "Doublons"),
    "duplicates_folder": ("Folder to search for duplicates",
                          "Dossier où chercher les doublons"),
    "searching_duplicates": ("Looking for duplicates…", "Recherche des doublons…"),
    "duplicates_found": ("{certain} certain duplicate(s), {possible} possible one(s).",
                         "{certain} doublon(s) certain(s), {possible} doublon(s) possible(s)."),
    "duplicates_intro": (
        "{certain} certain duplicate(s) (identical sound), already ticked. "
        "{possible} title(s) with several versions, your call (live, remaster, "
        "quality…).\nTicked files go to the trash.",
        "{certain} doublon(s) certain(s) (son identique), déjà cochés. "
        "{possible} titre(s) en plusieurs versions, à toi de voir (live, remaster, "
        "qualité…).\nLes fichiers cochés iront à la corbeille."),
    "certain_section": ("Certain duplicates", "Doublons certains"),
    "possible_section": ("Possible duplicates", "Doublons possibles"),
    "kept": ("KEPT", "GARDÉ"), "trash": ("TRASH", "CORBEILLE"),
    "size": ("{size:.1f} MB", "{size:.1f} Mo"),
    "close": ("Close", "Fermer"),
    "to_trash": ("Move to trash", "Mettre à la corbeille"),
    "warning": ("Warning", "Attention"),
    "keep_one": ("Keep at least one version of “{name}”.",
                 "Garde au moins une version de « {name} »."),
    "confirm_trash": ("Move {count} file(s) to the trash?",
                      "Mettre {count} fichier(s) à la corbeille ?"),
    "trashed": ("{count} file(s) moved to the trash.",
                "{count} fichier(s) mis à la corbeille."),
    "trash_failed": ("{count} could not be moved and were left in place.",
                     "{count} impossible(s) à déplacer, laissé(s) en place."),

    "merge": ("Merge featurings", "Regrouper les duos"),
    "merge_help": ("Reunite an album split in two by a featuring",
                   "Réunit un album coupé en deux par un featuring"),
    "library_folder": ("Your sorted library", "Ta bibliothèque triée"),
    "nothing_to_merge": ("No album is split by a featuring.",
                         "Aucun album coupé en deux par un featuring."),
    "confirm_merge": ("Merge {count} album(s)? The “album artist” tag is added "
                      "where it is missing.",
                      "Regrouper {count} album(s) ? Le tag « artiste de l'album » "
                      "sera ajouté là où il manque."),

    # Messages from the analysis
    "unreadable": ("Unreadable: {path} ({error})", "Illisible : {path} ({error})"),
    "deezer_error": ("No answer from Deezer: {error}",
                     "Pas de réponse de Deezer : {error}"),
    "aborted": ("Online search abandoned, using the tags only.",
                "Recherche abandonnée, on continue avec les tags seuls."),
    "unanswered": ("{count} search(es) unanswered: analyse again to retry them.",
                   "{count} recherche(s) sans réponse : relance l'analyse pour les refaire."),
    "already_there": ("{count} track(s) already in your library: left where they are.",
                      "{count} morceau(x) déjà dans ta bibliothèque : laissé(s) où ils sont."),

    # Command line
    "ask_source": ("Folder with your messy music: ",
                   "Dossier où se trouve ta musique en vrac : "),
    "ask_destination": ("Folder for the sorted music: ",
                        "Dossier pour la musique triée : "),
    "nothing_found": ("No FLAC or MP3 file found.", "Aucun fichier FLAC ou MP3 trouvé."),
    "preview_file": ("Check the planned result in: {path}",
                     "Regarde le résultat prévu dans : {path}"),
    "ask_copy": ("Start copying? (yes/no): ", "Lancer la copie ? (oui/non) : "),
    "yes": ("yes", "oui"),
    "cancelled": ("Cancelled, nothing was copied.", "Annulé, rien n'a été copié."),
}

LANGUAGES = {"en": "English", "fr": "Français"}


def system_language():
    """'fr' on a French system, 'en' everywhere else."""
    name = (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES")
            or os.environ.get("LANG") or locale.getlocale()[0] or "")
    return "fr" if name.lower().startswith("fr") else "en"


class Translator:
    def __init__(self, language=None):
        self.language = language if language in LANGUAGES else system_language()

    def __call__(self, key, **values):
        return TEXTS[key][self.language == "fr"].format(**values)
