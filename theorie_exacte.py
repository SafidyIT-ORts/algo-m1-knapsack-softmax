"""
theorie_exacte.py : calcule la probabilité EXACTE de succès d'une tentative,
sans tirer de nombres aléatoires (en explorant tous les chemins possibles).

Cela sert de "preuve" : les taux MESURÉS par simulation doivent être proches
de ces valeurs exactes. Fonctionne pour les petites instances (n <= ~12).
"""

from functools import lru_cache

from sac import probabilites


def proba_succes_exacte(objets, K, V, scores, T):
    n = len(objets)

    @lru_cache(maxsize=None)
    def f(masque, poids, valeur):
        # masque : ensemble des objets déjà pris, écrit en binaire
        if valeur >= V:
            return 1.0
        candidats = [j for j in range(n)
                     if not (masque >> j) & 1 and poids + objets[j][0] <= K]
        if not candidats:
            return 0.0
        probas = probabilites(candidats, scores, T)
        return sum(p * f(masque | (1 << j), poids + objets[j][0], valeur + objets[j][1])
                   for p, j in zip(probas, candidats) if p > 0)

    return f(0, 0, 0)
