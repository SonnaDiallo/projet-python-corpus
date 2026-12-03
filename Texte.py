"""Module Texte : fonctions de nettoyage et de découpage du texte (TD6, partie 2)."""

import re


def supprimer_balises(chaine):
    """Remplace chaque balise HTML (de '<' à '>', sans '>' au milieu) par un espace (TD6, 2.1)."""
    return re.sub(r"<[^>]*>", " ", chaine)


def nettoyer_texte(chaine):
    """Chaîne de traitements appliquée à un texte (TD6, 2.2) :
        1. suppression des balises HTML
        2. mise en minuscules
        3. remplacement des retours à la ligne et tabulations par des espaces
        4. suppression des apostrophes internes ("it's" -> "its")
        5. remplacement des chiffres et de la ponctuation par des espaces
        6. réduction des espaces multiples
    """
    chaine = supprimer_balises(chaine)
    chaine = chaine.lower()
    chaine = re.sub(r"[\n\r\t]+", " ", chaine)
    chaine = re.sub(r"(?<=\w)['’](?=\w)", "", chaine)
    chaine = re.sub(r"[\d_]|[^\w\s]", " ", chaine)
    return re.sub(r"\s+", " ", chaine).strip()


def tokeniser(chaine):
    """Découpe un texte en mots : espace, tabulation, ponctuation... servent de délimiteurs."""
    return [mot for mot in re.split(r"[\W_]+", chaine) if mot]
