"""Module SearchEngine : moteur de recherche par mots-clefs (TD7).

La matrice Documents x Mots est construite à la main (pas de scikit-learn) ;
scipy.sparse sert uniquement à stocker efficacement cette matrice très creuse.
"""

from collections import Counter

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, diags

from Texte import nettoyer_texte, tokeniser


class SearchEngine:
    """Moteur de recherche construit à partir d'un objet Corpus.

    Attributs :
        vocab     : {mot : {"id", "tf", "df"}} (TD7 1.1 et 1.3)
        mat_TF    : matrice creuse documents x mots, valeurs = nombre d'occurrences (1.2)
        idf       : vecteur des IDF, un par mot (1.4)
        mat_TFxIDF: matrice creuse documents x mots, valeurs = TF x IDF (1.4)
    """

    def __init__(self, corpus):
        self.corpus = corpus
        self.docs = list(corpus.getId2doc().values())
        self.__construire_vocab()
        self.__construire_mat_TF()
        self.__calculer_stats_vocab()
        self.__construire_mat_TFxIDF()

    # ---------- Partie 1 : matrice Documents x Mots ----------

    def __construire_vocab(self):
        #1.1 : vocabulaire trié par ordre alphabétique (déjà construit par Corpus).
        self.vocab = {mot: dict(infos) for mot, infos in self.corpus.getVocabulaire().items()}
        self.mots = list(self.vocab)  # mots[j] = mot de la colonne j

    def __construire_mat_TF(self):
        #1.2 : matrice TF, construite en COO (lignes, colonnes, valeurs) puis convertie en CSR.
        lignes, colonnes, valeurs = [], [], []
        for i, doc in enumerate(self.docs):
            compte = Counter(tokeniser(nettoyer_texte(doc.getTexte())))
            for mot, nb in compte.items():
                lignes.append(i)
                colonnes.append(self.vocab[mot]["id"])
                valeurs.append(nb)
        self.mat_TF = csr_matrix((valeurs, (lignes, colonnes)),
                                 shape=(len(self.docs), len(self.vocab)), dtype=float)

    def __calculer_stats_vocab(self):
        #1.3 : tf (total d'occurrences) et df (nombre de documents) calculés depuis la matrice.
        tf = np.asarray(self.mat_TF.sum(axis=0)).ravel()
        df = self.mat_TF.getnnz(axis=0)      # nombre de cases non nulles par colonne
        for mot, infos in self.vocab.items():
            infos["tf"] = int(tf[infos["id"]])
            infos["df"] = int(df[infos["id"]])

    def __construire_mat_TFxIDF(self):
        #1.4 : TFxIDF avec idf = log(N / df).
        n_docs = len(self.docs)
        df = np.array([self.vocab[mot]["df"] for mot in self.mots], dtype=float)
        self.idf = np.log(n_docs / df)
        self.mat_TFxIDF = (self.mat_TF @ diags(self.idf)).tocsr()

    # ---------- Partie 2 : moteur de recherche ----------

    def vecteur_requete(self, requete):
        #Transforme les mots-clefs en vecteur (1 x nombre de mots) ; mots inconnus ignorés.
        compte = Counter(m for m in tokeniser(nettoyer_texte(requete)) if m in self.vocab)
        colonnes = [self.vocab[m]["id"] for m in compte]
        return csr_matrix((list(compte.values()), ([0] * len(colonnes), colonnes)),
                          shape=(1, len(self.vocab)), dtype=float)

    def search(self, requete, n=5, mesure="tfidf"):
        """Retourne les n meilleurs documents pour la requête, sous forme de DataFrame.

        mesure : "tfidf" (par défaut) ou "tf" ; la similarité est le cosinus.
        Colonnes : score, titre, auteur, date, origine, url (l'index est l'id du document).
        """
        mat = self.mat_TFxIDF if mesure == "tfidf" else self.mat_TF
        q = self.vecteur_requete(requete)
        if mesure == "tfidf":
            q = q.multiply(self.idf).tocsr()   # la requête est pondérée comme les documents

        produit = (mat @ q.T).toarray().ravel()                  # produit scalaire
        normes = np.sqrt(mat.multiply(mat).sum(axis=1)).A1 * np.sqrt(q.multiply(q).sum())
        scores = np.divide(produit, normes, out=np.zeros_like(produit), where=normes > 0)

        ordre = [i for i in np.argsort(-scores)[:n] if scores[i] > 0]
        return pd.DataFrame({"score": [scores[i] for i in ordre],
                             "titre": [self.docs[i].getTitre() for i in ordre],
                             "auteur": [self.docs[i].getAuteur() for i in ordre],
                             "date": [self.docs[i].getDate() for i in ordre],
                             "origine": [self.docs[i].getOrigine() for i in ordre],
                             "url": [self.docs[i].getUrl() for i in ordre]},
                            index=ordre, columns=["score", "titre", "auteur", "date", "origine", "url"])
