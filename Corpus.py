"""Module Corpus : gère une collection de documents et d'auteurs (TD4, partie 3)."""

from datetime import datetime
import re
import pandas as pd

from collections import Counter

from Author import Author
from Document import Document
from Texte import nettoyer_texte, tokeniser

"""le decorateur Singleton pour garantir qu'il n'existe qu'une seule instance de corpus
permet d'utiliser toujours le même objet Corpus, plutôt que de créer plusieurs corpus différents """
def singleton(cls):
    instances = [None]

    def wrapper(*args, **kwargs):
        if instances[0] is None:
            instances[0] = cls(*args, **kwargs)

        return instances[0]

    return wrapper
@singleton
class Corpus:
    """Un corpus de documents, avec ses auteurs.

    Attributs :
        nom    : nom du corpus
        authors: dictionnaire {nom de l'auteur : objet Author}
        id2doc : dictionnaire {identifiant : objet Document}
        ndoc   : nombre de documents
        naut   : nombre d'auteurs
    """

    def __init__(self, nom):
        self.__nom = nom
        self.__authors = {}
        self.__id2doc = {}
        self.__ndoc = 0
        self.__naut = 0
        # Caches du TD6 : calculés au premier appel, invalidés si le corpus change
        self.__chaine = None    # texte de tout le corpus concaténé
        self.__vocab = None     # {mot : {"id", "tf", "df"}}
        self.__freq = None      # DataFrame des fréquences

    #Accesseurs
    def getNom(self):
        return self.__nom

    def getAuthors(self):
        return self.__authors

    def getId2doc(self):
        return self.__id2doc

    def getNdoc(self):
        return self.__ndoc

    def getNaut(self):
        return self.__naut

    def add(self, document):
        #Ajoute un document au corpus et met à jour l'auteur correspondant.
        self.__chaine = self.__vocab = self.__freq = None  # invalide les caches
        doc_id = self.__ndoc  # identifiant unique généré au fur et à mesure
        self.__id2doc[doc_id] = document
        self.__ndoc += 1

        # Si l'auteur est inconnu, on crée une nouvelle instance d'Author
        if document.getAuteur() not in self.__authors:
            self.__authors[document.getAuteur()] = Author(document.getAuteur())
            self.__naut += 1
        self.__authors[document.getAuteur()].add(doc_id, document)
        return doc_id

    def get_author(self, nom):
        #Renvoie l'objet Author correspondant, ou None s'il est inconnu.
        return self.__authors.get(nom)

    def afficher_par_date(self, n=5):
        #Affiche les n documents les plus récents (documents sans date en dernier).
        docs = sorted(self.__id2doc.values(),
                      key=lambda d: d.getDate() or datetime.min,
                      reverse=True)
        for doc in docs[:n]:
            print(f"{doc.getDate()} | {doc}")

    def afficher_par_titre(self, n=5):
        #Affiche les n premiers documents par ordre alphabétique de titre.
        docs = sorted(self.__id2doc.values(), key=lambda d: d.getTitre().lower())
        for doc in docs[:n]:
            print(f"{doc.getTitre()} | {doc.getDate()}")

    def __repr__(self):
        return f"Corpus '{self.__nom}' : {self.__ndoc} documents, {self.__naut} auteurs"

    # ---------- Sauvegarde / chargement via un DataFrame ----------

    def save(self, chemin):
        #Enregistre le corpus dans un fichier CSV (séparateur tabulation).
        lignes = [{"id": i,
                   "titre": d.getTitre(),
                   "auteur": d.getAuteur(),
                   "date": d.getDate().isoformat() if d.getDate() else "",
                   "url": d.getUrl(),
                   "texte": d.getTexte(),
                   "origine": d.getOrigine()}
                  for i, d in self.__id2doc.items()]
        pd.DataFrame(lignes).to_csv(chemin, sep="\t", index=False)

    def load(self, chemin):
        #Recharge le corpus depuis un CSV créé par save (remplace le contenu actuel).
        df = pd.read_csv(chemin, sep="\t", keep_default_na=False)
        self.__authors, self.__id2doc = {}, {}
        self.__ndoc = self.__naut = 0
        self.__chaine = self.__vocab = self.__freq = None
        for _, ligne in df.iterrows():
            self.add(Document(titre=ligne["titre"],
                              auteur=ligne["auteur"],
                              date=Document.parse_date(ligne["date"]),
                              url=ligne["url"],
                              texte=ligne["texte"],
                              origine=ligne["origine"]))

    def afficher(self):
        for document in self.__id2doc.values():
            print(f"{document.getTitre()}, source: {document.getType()}")

    # ---------- TD6 partie 1 : expressions régulières ----------

    def __get_chaine(self):
        #Concatène tous les textes une seule fois (au premier appel), un document par ligne.
        if self.__chaine is None:
            textes = [" ".join(d.getTexte().split()) for d in self.__id2doc.values()]
            self.__chaine = "\n".join(textes)
        return self.__chaine

    def __occurrences(self, motif, regex):
        #Renvoie (chaine, liste des correspondances) du motif dans la chaîne du corpus.
        if not regex:
            motif = re.escape(motif)
        chaine = self.__get_chaine()
        return chaine, list(re.finditer(motif, chaine, flags=re.IGNORECASE))

    def search(self, motif, contexte=40, regex=False):
        """Retourne la liste des passages contenant le mot-clef (TD6, 1.1).

        Un passage = l'occurrence entourée de `contexte` caractères de chaque côté,
        sans jamais dépasser les limites du document. Insensible à la casse ;
        `regex=True` permet de passer une expression régulière au lieu d'un texte brut.
        """
        df = self.concorde(motif, contexte, regex)
        return (df["contexte gauche"] + df["motif trouvé"] + df["contexte droit"]).tolist()

    def concorde(self, motif, contexte=30, regex=False):
        """Concordancier de l'expression (TD6, 1.2) : DataFrame avec les colonnes
        'contexte gauche', 'motif trouvé' et 'contexte droit'."""
        chaine, trouves = self.__occurrences(motif, regex)
        lignes = []
        for m in trouves:
            debut = max(m.start() - contexte, chaine.rfind("\n", 0, m.start()) + 1)
            fin = m.end() + contexte
            saut = chaine.find("\n", m.end())
            if saut != -1:
                fin = min(fin, saut)
            lignes.append({"contexte gauche": chaine[debut:m.start()],
                           "motif trouvé": m.group(),
                           "contexte droit": chaine[m.end():fin]})
        return pd.DataFrame(lignes, columns=["contexte gauche", "motif trouvé", "contexte droit"])

    # ---------- TD6 partie 2 : statistiques textuelles ----------

    def __construire_vocabulaire(self):
        """Construit vocabulaire et fréquences en UN SEUL parcours du corpus (TD6, 2.3 à 2.5).

        Pour chaque document : nettoyage, découpage en mots, puis
          - tf (term frequency)     : nombre total d'occurrences du mot dans le corpus
          - df (document frequency) : nombre de documents contenant le mot
        Le dictionnaire vocab évite les doublons (pas besoin d'un set intermédiaire).
        """
        vocab = {}
        for doc in self.__id2doc.values():
            mots = tokeniser(nettoyer_texte(doc.getTexte()))
            for mot, nb in Counter(mots).items():
                if mot not in vocab:
                    vocab[mot] = {"id": len(vocab), "tf": 0, "df": 0}
                vocab[mot]["tf"] += nb
                vocab[mot]["df"] += 1
        #tri des mots par ordre alphabetique et attribution des id definitifs
        vocab = {mot:{"id":i, "tf": vocab[mot]["tf"], "df": vocab[mot]["df"]}
                for i, mot in enumerate(sorted(vocab))}       
        self.__vocab = vocab
        self.__freq = (pd.DataFrame({"mot": list(vocab),
                                     "term frequency": [v["tf"] for v in vocab.values()],
                                     "document frequency": [v["df"] for v in vocab.values()]})
                       .sort_values(["term frequency", "mot"], ascending=[False, True])
                       .set_index("mot"))

    def getVocabulaire(self):
        #Dictionnaire {mot : {"id", "tf", "df"}} (calculé au premier appel).
        if self.__vocab is None:
            self.__construire_vocabulaire()
        return self.__vocab

    def getFreq(self):
        #Tableau pandas des fréquences : une ligne par mot, trié par fréquence décroissante.
        if self.__freq is None:
            self.__construire_vocabulaire()
        return self.__freq

    def stats(self, n=10):
        """Affiche le nombre de mots différents et les n mots les plus fréquents (TD6, partie 2)."""
        freq = self.getFreq()
        print(f"Nombre de documents      : {self.__ndoc}")
        print(f"Nombre total de mots     : {freq['term frequency'].sum()}")
        print(f"Nombre de mots différents: {len(freq)}")
        print(f"\n{n} mots les plus fréquents :")
        print(freq.head(n))
        return freq
