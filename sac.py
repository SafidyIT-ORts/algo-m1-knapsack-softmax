"""
sac.py : le coeur du projet "Sac à dos 0-1".

Idée générale :
  - on construit un sac objet par objet, en TIRANT AU HASARD l'objet suivant ;
  - un VALIDATEUR (toujours le même) dit si le sac obtenu est bon ;
  - la seule chose qui change d'une stratégie à l'autre, c'est la règle de choix
    (uniforme, glouton, softmax).

Vocabulaire :
  objets   : liste de couples (poids, valeur), l'indice de l'objet est sa position
  K        : capacité du sac (poids maximum)
  V        : cible (valeur minimum à atteindre)
  témoin   : la liste des indices des objets pris, quand elle est valide
"""

import json
import math
import random


# ----------------------------------------------------------------------------
# Lecture d'une instance
# ----------------------------------------------------------------------------
def charger_instance(chemin):
    """Lit un fichier JSON d'instance et renvoie (objets, K, V, dictionnaire brut)."""
    with open(chemin, encoding="utf-8") as f:
        d = json.load(f)
    objets = [(int(w), int(v)) for w, v in d["objets"]]
    return objets, int(d["capacite"]), int(d["cible"]), d


# ----------------------------------------------------------------------------
# Partie 1 : le validateur
# ----------------------------------------------------------------------------
def diagnostic(objets, K, V, indices):
    """
    Vérifie un sac et explique le verdict.
    Renvoie (poids, valeur, est_valide, raison).
    Ordre des vérifications : indices existants, pas de doublon, poids, valeur.
    """
    n = len(objets)
    # 1) chaque indice doit être un entier entre 0 et n-1
    for i in indices:
        if not isinstance(i, int) or i < 0 or i >= n:
            return 0, 0, False, f"indice invalide : {i}"
    # 2) pas de doublon (chaque objet est pris AU PLUS une fois)
    if len(set(indices)) != len(indices):
        return 0, 0, False, "doublon dans les indices"
    # 3) on additionne poids et valeurs
    poids = sum(objets[i][0] for i in indices)
    valeur = sum(objets[i][1] for i in indices)
    # 4) les deux inégalités
    if poids > K:
        return poids, valeur, False, f"trop lourd ({poids} > {K})"
    if valeur < V:
        return poids, valeur, False, f"valeur insuffisante ({valeur} < {V})"
    return poids, valeur, True, "valide"


def valider(objets, K, V, indices):
    """Le validateur : True si le sac est valide (poids <= K et valeur >= V)."""
    return diagnostic(objets, K, V, indices)[2]


# ----------------------------------------------------------------------------
# Partie 2 : qualités (scores) des objets
# ----------------------------------------------------------------------------
def qualites(objets, critere):
    """
    Score de chaque objet.
      critere = "valeur"  -> q_i = v_i
      critere = "densite" -> q_i = v_i / w_i
    """
    if critere == "valeur":
        return [v for (_, v) in objets]
    if critere == "densite":
        return [v / w for (w, v) in objets]
    raise ValueError("critère inconnu : " + critere)


def normaliser(scores):
    """
    Normalisation min-max dans [0, 1] (une fois par instance) :
    q'_i = (q_i - min) / (max - min). Si tous les scores sont égaux, on met 1.
    """
    lo, hi = min(scores), max(scores)
    if hi == lo:
        return [1.0] * len(scores)
    return [(q - lo) / (hi - lo) for q in scores]


# ----------------------------------------------------------------------------
# Le choix d'un objet : uniforme, glouton (T = 0) ou softmax (T > 0)
# ----------------------------------------------------------------------------
def probabilites(candidats, scores, T):
    """
    Probabilité de chaque candidat (même ordre que la liste `candidats`).
      T = None : uniforme (1/|F| pour chacun)
      T = 0    : glouton, on répartit à égalité entre les objets de score maximal
      T > 0    : softmax  a_i = exp((q_i - m) / T),  P_i = a_i / somme des a_j
                 (m = plus grand score parmi les candidats : il évite des exp énormes)
    """
    if T is None:
        return [1.0 / len(candidats)] * len(candidats)

    qs = [scores[j] for j in candidats]
    m = max(qs)
    if T == 0:
        meilleurs = [q == m for q in qs]
        nb = sum(meilleurs)
        return [1.0 / nb if b else 0.0 for b in meilleurs]

    a = [math.exp((q - m) / T) for q in qs]
    somme = sum(a)
    return [x / somme for x in a]


def choisir(candidats, scores, T, rng):
    """
    Tire UN objet parmi `candidats`.
    On tire un seul nombre u dans [0, 1[ puis on parcourt les probabilités cumulées :
    on renvoie le premier objet dont le cumul dépasse STRICTEMENT u.
    Si les arrondis empêchent tout dépassement, on renvoie le dernier candidat.
    """
    probas = probabilites(candidats, scores, T)
    u = rng.random()
    cumul = 0.0
    for j, p in zip(candidats, probas):
        cumul += p
        if cumul > u:
            return j
    return candidats[-1]


# ----------------------------------------------------------------------------
# Une tentative, puis un solveur à budget
# ----------------------------------------------------------------------------
def tentative(objets, K, V, scores, T, rng):
    """
    Une tentative de construction. On part du sac vide, puis on répète :
      1. si la valeur emportée >= V : succès, on renvoie le témoin ;
      2. on liste les objets inutilisés qui tiennent encore (poids + w_j <= K) ;
      3. s'il n'y en a aucun : échec, on renvoie None ;
      4. sinon on en tire UN avec `choisir` et on l'ajoute au sac.
    """
    n = len(objets)
    pris = []                 # indices des objets pris (x_i = 1)
    utilise = [False] * n
    poids = 0
    valeur = 0
    while True:
        if valeur >= V:
            return pris if valider(objets, K, V, pris) else None
        candidats = [j for j in range(n)
                     if not utilise[j] and poids + objets[j][0] <= K]
        if not candidats:
            return None
        j = choisir(candidats, scores, T, rng)
        utilise[j] = True
        pris.append(j)
        poids += objets[j][0]
        valeur += objets[j][1]


def solveur_budget(objets, K, V, scores, T, rng, budget):
    """
    Enchaîne au plus `budget` tentatives (chacune repart du sac vide).
    Renvoie ("OUI", temoin, nb_tentatives_utilisees) au premier témoin validé,
    sinon ("INCONNU", None, budget).
    """
    for essai in range(1, budget + 1):
        temoin = tentative(objets, K, V, scores, T, rng)
        if temoin is not None:
            return "OUI", sorted(temoin), essai
    return "INCONNU", None, budget
