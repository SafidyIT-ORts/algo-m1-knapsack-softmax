"""
experiences.py : lance TOUTES les expériences du hackathon et écrit les CSV et la courbe.

Utilisation (depuis la racine du dépôt) :
    python experiences.py            # tout (parties 1, 2, 3 et approfondissement)
    python experiences.py partie3    # une seule partie : partie1, partie2, partie3, approfondissement

Protocole (identique partout) :
  - graines : 101, 202, 303 ; 300 tentatives par graine et par réglage ;
  - un générateur random.Random(graine) NEUF pour chaque (instance, réglage, graine) ;
  - un seul tirage de u par choix d'objet ;
  - les scores sont normalisés (min-max) une fois par instance, sauf la question 5 (densités brutes).
"""

import csv
import math
import os
import random
import sys

from sac import (charger_instance, diagnostic, normaliser, probabilites, qualites,
                 solveur_budget, tentative)
from theorie_exacte import proba_succes_exacte

GRAINES = [101, 202, 303]
TENTATIVES = 300
DOSSIER_INSTANCES = "instances"
DOSSIER_RESULTATS = "resultats"


def instance(nom):
    return charger_instance(os.path.join(DOSSIER_INSTANCES, nom + ".json"))


def ecrire_csv(nom_fichier, colonnes, lignes):
    os.makedirs(DOSSIER_RESULTATS, exist_ok=True)
    chemin = os.path.join(DOSSIER_RESULTATS, nom_fichier)
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(colonnes)
        w.writerows(lignes)
    print("  écrit :", chemin)


def mesurer(objets, K, V, scores, T, graine, nb=TENTATIVES):
    """Nombre de tentatives réussies sur `nb` tentatives, avec une graine donnée."""
    rng = random.Random(graine)
    return sum(1 for _ in range(nb) if tentative(objets, K, V, scores, T, rng) is not None)


# ----------------------------------------------------------------------------
# PARTIE 1
# ----------------------------------------------------------------------------
def partie1():
    print("== Partie 1 ==")
    objets, K, V, _ = instance("cours_3")
    noms = ["A", "B", "C"]

    # Question 1 : calculs à la main, vérifiés par le programme
    print("  Question 1 (cours_3, K=6, V=10)")
    for indices in ([0, 1], [0], [1, 2]):
        p, v, ok, raison = diagnostic(objets, K, V, indices)
        print("   ", {noms[i] for i in indices}, "poids", p, "valeur", v, "->", ok, "|", raison)

    # Premier contrôle : tentative uniforme sur cours_3
    scores = [1.0] * len(objets)           # inutile pour l'uniforme
    lignes, tot_s, tot_n = [], 0, 0
    for g in GRAINES:
        s = mesurer(objets, K, V, scores, None, g)
        lignes.append(["cours_3", g, TENTATIVES, s, round(s / TENTATIVES, 4)])
        tot_s += s
        tot_n += TENTATIVES
    lignes.append(["cours_3", "total", tot_n, tot_s, round(tot_s / tot_n, 4)])
    ecrire_csv("partie1_uniforme_cours3.csv",
               ["instance", "graine", "tentatives", "succes", "taux"], lignes)
    print("  uniforme cours_3 : taux mesuré", tot_s / tot_n, "(prédiction 2/3 =", round(2 / 3, 4), ")")

    # Solveur à budget : cours_3 (OUI attendu) et impossible_3 (INCONNU attendu)
    budget = 50
    lignes = []
    for nom in ("cours_3", "impossible_3"):
        obj, K2, V2, _ = instance(nom)
        for g in GRAINES:
            rng = random.Random(g)
            rep, temoin, utilises = solveur_budget(obj, K2, V2, [1.0] * len(obj), None, rng, budget)
            lignes.append([nom, g, budget, rep, utilises,
                           "" if temoin is None else " ".join(noms[i] for i in temoin)])
            print("  solveur à budget", nom, "graine", g, "->", rep, utilises, "tentative(s)", temoin)
    ecrire_csv("partie1_solveur_budget.csv",
               ["instance", "graine", "budget", "reponse", "tentatives_utilisees", "temoin"], lignes)


# ----------------------------------------------------------------------------
# PARTIE 2
# ----------------------------------------------------------------------------
def partie2():
    print("== Partie 2 ==")
    # Question 5 : densités BRUTES, T = 0,10, premier tirage de cours_3
    objets, K, V, _ = instance("cours_3")
    q = qualites(objets, "densite")
    candidats = [0, 1, 2]
    probas = probabilites(candidats, q, 0.10)
    m = max(q)
    a = [math.exp((x - m) / 0.10) for x in q]
    cumul, lignes = 0.0, []
    for nom, qi, ai, pi in zip("ABC", q, a, probas):
        cumul += pi
        lignes.append([nom, round(qi, 4), round(ai, 4), round(pi, 4), round(cumul, 4)])
        print("  Q5", nom, "q=%.4f a=%.4f P=%.4f cumul=%.4f" % (qi, ai, pi, cumul))
    ecrire_csv("partie2_question5.csv", ["objet", "densite", "a", "P", "cumul"], lignes)

    # Vérification du tirage pondéré sur une liste fixe : 200 000 tirages
    nb = 200000
    rng = random.Random(101)
    from sac import choisir
    compte = [0, 0, 0]
    for _ in range(nb):
        compte[choisir(candidats, q, 0.10, rng)] += 1
    lignes = [[nom, round(p, 4), round(c / nb, 4)] for nom, p, c in zip("ABC", probas, compte)]
    for l in lignes:
        print("  fréquence", l)
    ecrire_csv("partie2_verification_tirage.csv",
               ["objet", "probabilite_attendue", "frequence_observee"], lignes)

    # qualite_6 : uniforme, glouton par valeur, glouton par densité (scores normalisés)
    objets, K, V, _ = instance("qualite_6")
    reglages = [("Uniforme", None, None),
                ("Glouton par valeur", "valeur", 0),
                ("Glouton par densité", "densite", 0)]
    lignes = []
    for nom, critere, T in reglages:
        sc = normaliser(qualites(objets, critere)) if critere else [1.0] * len(objets)
        ts, tn = 0, 0
        for g in GRAINES:
            s = mesurer(objets, K, V, sc, T, g)
            lignes.append(["qualite_6", nom, g, TENTATIVES, s, round(s / TENTATIVES, 4)])
            ts += s
            tn += TENTATIVES
        lignes.append(["qualite_6", nom, "total", tn, ts, round(ts / tn, 4)])
        print("  qualite_6", nom, ts, "/", tn)
    ecrire_csv("partie2_qualite6.csv",
               ["instance", "politique", "graine", "tentatives", "succes", "taux"], lignes)


# ----------------------------------------------------------------------------
# PARTIE 3
# ----------------------------------------------------------------------------
REGLAGES_P3 = [("Uniforme", None), ("Glouton par densité (T = 0)", 0.0),
               ("T = 0,05", 0.05), ("T = 0,15", 0.15), ("T = 0,30", 0.30),
               ("T = 0,70", 0.70), ("T = 2", 2.0)]


def partie3():
    print("== Partie 3 ==")
    objets, K, V, _ = instance("compromis_10")
    sc = normaliser(qualites(objets, "densite"))
    lignes, resume = [], []
    for nom, T in REGLAGES_P3:
        ts, tn = 0, 0
        for g in GRAINES:
            s = mesurer(objets, K, V, sc, T, g)
            lignes.append(["compromis_10", nom, "" if T is None else T, g, TENTATIVES, s,
                           round(s / TENTATIVES, 4)])
            ts += s
            tn += TENTATIVES
        theorie = proba_succes_exacte(objets, K, V, sc, T)
        resume.append((nom, T, ts, tn, ts / tn, theorie))
        print("  %-30s %4d / %d  taux mesuré %.4f   théorie exacte %.4f" % (nom, ts, tn, ts / tn, theorie))
    ecrire_csv("partie3_compromis10.csv",
               ["instance", "reglage", "T", "graine", "tentatives", "succes", "taux"], lignes)
    ecrire_csv("partie3_resume.csv",
               ["reglage", "T", "succes_total", "tentatives_total", "taux_mesure", "taux_theorique_exact"],
               [[n, "" if T is None else T, s, t, round(x, 4), round(th, 4)] for n, T, s, t, x, th in resume])

    # Courbe : taux de succès en fonction de T, avec la référence uniforme
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    pts = [(T, x * 100, th * 100) for n, T, s, t, x, th in resume if T is not None]
    uniforme = [x * 100 for n, T, s, t, x, th in resume if T is None][0]
    # T = 0 est placé à 0,02 sur l'axe logarithmique (le log de 0 n'existe pas)
    xs = [0.02 if T == 0 else T for T, _, _ in pts]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot(xs, [p[1] for p in pts], "o-", color="#1b6b3a", label="mesuré (900 tentatives par T)")
    ax.plot(xs, [p[2] for p in pts], "s--", color="#999999", markersize=4, label="probabilité exacte (théorie)")
    ax.axhline(uniforme, color="#c0392b", linestyle=":", label="référence uniforme (%.1f %%)" % uniforme)
    ax.set_xscale("log")
    ax.set_xticks(xs)
    ax.set_xticklabels(["0\n(glouton)" if x == 0.02 else str(x).replace(".", ",") for x in xs])
    ax.set_xlabel("température T (échelle logarithmique)")
    ax.set_ylabel("taux de succès (%)")
    ax.set_title("compromis_10 : taux de succès en fonction de T")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    os.makedirs(DOSSIER_RESULTATS, exist_ok=True)
    fig.savefig(os.path.join(DOSSIER_RESULTATS, "courbe_temperature.png"), dpi=150)
    print("  écrit : resultats/courbe_temperature.png")


# ----------------------------------------------------------------------------
# APPROFONDISSEMENT
# ----------------------------------------------------------------------------
def approfondissement():
    print("== Approfondissement ==")
    methodes = [("Uniforme", None), ("Glouton par densité", 0.0), ("Softmax T = 0,15", 0.15)]
    lignes, resume = [], []
    for famille in ("independante", "correlee"):
        for n in (12, 24, 48):
            nom = "%s_%d" % (famille, n)
            objets, K, _, brut = instance(nom)
            opt = brut["optimum"]
            sc = normaliser(qualites(objets, "densite"))
            for frac in (0.70, 0.90, 1.00):
                cible = math.ceil(frac * opt)       # arrondie à l'entier supérieur
                for mnom, T in methodes:
                    ts, tn = 0, 0
                    for g in GRAINES:
                        s = mesurer(objets, K, cible, sc, T, g)
                        lignes.append([nom, famille, n, frac, cible, mnom, g, TENTATIVES, s,
                                       round(s / TENTATIVES, 4)])
                        ts += s
                        tn += TENTATIVES
                    resume.append([nom, famille, n, frac, cible, mnom, ts, tn, round(ts / tn, 4)])
                    print("  %-16s cible %3d%% (%d) %-20s %3d/%d" % (nom, frac * 100, cible, mnom, ts, tn))
    ecrire_csv("approfondissement.csv",
               ["instance", "famille", "n", "fraction_optimum", "cible", "methode", "graine",
                "tentatives", "succes", "taux"], lignes)
    ecrire_csv("approfondissement_resume.csv",
               ["instance", "famille", "n", "fraction_optimum", "cible", "methode",
                "succes_total", "tentatives_total", "taux"], resume)


PARTIES = {"partie1": partie1, "partie2": partie2, "partie3": partie3,
           "approfondissement": approfondissement}

if __name__ == "__main__":
    demandes = sys.argv[1:] or list(PARTIES)
    for d in demandes:
        PARTIES[d]()
