# Dashboard d’analyse de volatilité

## 1. Objet du travail

Ce projet répond au besoin d'une équipe de gestion actions souhaitant comprendre rapidement :

- l'évolution du niveau de volatilité d'un titre ;
- le caractère inhabituel ou habituel de sa volatilité actuelle ;
- les risques liés à sa trajectoire de prix ;
- la qualité des données utilisées.

Le dashboard a été développé pour deux actions européennes :

- Siemens Energy : `ENR.DE`
- SMA Solar Technology : `S92.DE`

L'application permet de comparer plusieurs horizons, plusieurs fenêtres de volatilité et différentes périodes historiques.

## 2. Technologie retenue

Le choix de Streamlit permet de livrer rapidement une application web interactive sans imposer une séparation front-end/back-end complexe.

| Composant | Technologie | Rôle |
|---|---|---|
| Interface | Streamlit | Paramètres, onglets, cartes, tableaux et graphiques |
| Données | yfinance | Récupération des cours Yahoo Finance |
| Traitement | pandas, NumPy | Séries temporelles, rendements et statistiques |
| Calendrier | exchange-calendars | Séances Xetra sans week-ends ni jours fériés |
| Visualisation | Plotly | Graphiques interactifs |
| Tests | pytest | Contrôles unitaires de la chaîne analytique |
| Export | pandas | Téléchargement des indicateurs au format CSV |

## 3. Sources de données

Trois modes sont proposés :

1. **Yahoo Finance** : récupération du cours ajusté `Adj Close`.
2. **CSV autorisé** : import d'un fichier contenant `date` et `adjusted_close`.
3. **Simulation** : génération déterministe de cours pour démontrer l'application sans utiliser de cotation réelle.

La source Yahoo Finance est pratique pour un prototype, mais elle est décrite dans l'application comme une source non officielle. Elle ne garantit ni la continuité du service ni une validation professionnelle des données. En production, il faudrait remplacer cette source par un fournisseur autorisé.

Le fichier CSV doit être au format suivant :

```csv
date,adjusted_close
2026-11-02,100.25
2026-11-03,101.10
```

Les dates doivent être sans fuseau horaire et respecter le format `YYYY-MM-DD`.

## 4. Architecture du projet

La logique est séparée en modules afin de rendre le code lisible, testable et maintenable.

```text
app.py                 Interface Streamlit et orchestration
walkthrough.py         Démonstration hors interface
src/data_loader.py     Sources Yahoo, CSV et simulation
src/data_quality.py    Validation des données et calendrier Xetra
src/indicators.py      Rendements, volatilité et drawdown
src/risk_analysis.py   Percentile, statistiques et régimes
src/visualization.py   Graphiques Plotly
tests/test_core.py     Tests unitaires
data/                  Fichiers de données disponibles
```

Cette organisation sépare :

- la récupération des données ;
- leur validation ;
- le calcul des indicateurs ;
- l'analyse statistique ;
- la présentation graphique.

## 5. Préparation et qualité des données

Les cours sont alignés sur les séances attendues du calendrier Xetra. Les contrôles permettent d'identifier :

- les séances attendues ;
- les séances manquantes ;
- les lignes invalides ;
- les doublons ;
- les lignes hors période ou hors calendrier ;
- la date du dernier cours disponible.

Le système vérifie notamment :

- la présence des colonnes `date` et `adjusted_close` ;
- la lisibilité des dates ;
- le caractère numérique des cours ;
- la positivité des cours ;
- l'existence de cours contradictoires sur une même date ;
- l'historique exploitable minimal.

Les séances absentes ne sont pas reconstruites artificiellement. Elles restent à `NaN`, ce qui évite un faux historique créé par un `forward-fill`. Cette absence invalide les rendements voisins et les fenêtres de volatilité qui utilisent ces rendements.

## 6. Indicateurs calculés

### 6.1 Rendement logarithmique

Le rendement quotidien est calculé entre deux cours successifs :

```text
r(t) = ln(P(t) / P(t-1))
```

Les rendements logarithmiques permettent de travailler avec des variations multiplicatives et sont utilisés comme base des indicateurs de volatilité.

### 6.2 Volatilité réalisée

Trois fenêtres sont disponibles : 20, 60 et 90 séances. La volatilité est calculée avec l'écart-type échantillonnal puis annualisée selon une convention de 252 séances :

```text
sigma(t,w) = sqrt(252) * sqrt(somme(r(i) - moyenne(r))² / (w - 1))
```

La fenêtre n'est affichée que lorsqu'elle contient suffisamment de rendements valides. Cette approche transforme une dispersion historique de rendements en indicateur annuel comparable dans le temps.

### 6.3 Drawdown

Le drawdown mesure la baisse du cours depuis son maximum observé depuis le début de l'historique chargé :

```text
Drawdown(t) = P(t) / max(P(1) à P(t)) - 1
```

Cet indicateur complète la volatilité en montrant l'ampleur des pertes temporaires. Il ne prédit pas la durée future d'une baisse.

## 7. Positionnement historique

Pour répondre à la question « la situation actuelle est-elle particulière ? », la volatilité du jour d'arrêt est comparée à une distribution historique.

La référence est construite à partir des observations antérieures au jour d'arrêt :

- historique de référence configurable : 1, 3 ou 5 ans ;
- observation actuelle exclue de la référence ;
- minimum de 60 observations valides ;
- traitement des ex aequo dans le percentile ;
- comparaison indépendante des périodes affichées à l'écran.

Le percentile empirique est calculé ainsi :

```text
percentile = 100 *
  (nombre de valeurs strictement inférieures + 0.5 * nombre d'ex aequo)
  / nombre total de valeurs
```

Les indicateurs suivants sont affichés :

- volatilité actuelle ;
- médiane historique ;
- moyenne historique ;
- quartiles P25 et P75 ;
- P90 ;
- percentile empirique ;
- z-score ;
- régime descriptif.

Les régimes sont fixes et choisis pour faciliter la lecture :

| Percentile | Régime |
|---|---|
| inférieur à 25 | Faible |
| de 25 à moins de 75 | Habituel |
| de 75 à moins de 90 | Élevé |
| supérieur ou égal à 90 | Très élevé |

Ces seuils sont des conventions descriptives. Ils ne constituent ni une classification réglementaire ni une recommandation d'achat ou de vente.

## 8. Visualisations

L'interface est organisée en trois onglets.

### Synthèse

- quatre cartes : volatilité actuelle, médiane historique, rang percentile et régime ;
- courbe de volatilité avec repères Médiane et P90 ;
- cours ajusté sur la période affichée ;
- lecture métier concise.

### Analyse détaillée

- comparaison des volatilités à 20, 60 et 90 séances ;
- histogramme de la distribution historique ;
- moyenne, P25, P75, P90 et z-score ;
- courbe de drawdown ;
- aperçu des 20 dernières observations ;
- export CSV des indicateurs pour les sources autres que Yahoo Finance.

### Qualité et méthode

- rapport des anomalies détectées ;
- formule des rendements ;
- formule de la volatilité ;
- conventions méthodologiques ;
- avertissements sur les données et les limites.

Les graphiques Plotly sont interactifs : survol, zoom, déplacement et sélection des séries depuis la légende.

## 9. Limites méthodologiques

Plusieurs limites doivent être connues par l'utilisateur :

- Les fenêtres sont chevauchantes et les observations ne sont donc pas indépendantes.
- Le percentile historique décrit la position passée, pas une probabilité future.
- Une volatilité élevée indique une dispersion des rendements, mais pas leur direction.
- Le modèle ne fournit aucune prévision.
- L'application ne prend pas en compte les coûts de transaction, le spread ou le risque de liquidité.
- Les cours Yahoo Finance peuvent être révisés ou indisponibles.
- Le calendrier Xetra peut nécessiter une actualisation lors de changements exceptionnels.
- La date d'arrêt exclut la séance du jour par prudence.

## 10. Tests

La suite `tests/test_core.py` vérifie les fonctions centrales :

- rendements de cours constants ;
- formule du rendement logarithmique ;
- volatilité avec écart-type échantillonnal ;
- rupture des rendements sur une séance manquante ;
- gestion des doublons ;
- détection de cours contradictoires ;
- percentile avec ex aequo ;
- exclusion de l'observation actuelle ;
- gestion de la dernière volatilité indisponible ;
- seuils des régimes ;
- import CSV ;
- pipeline complet en mode Simulation ;
- présence des traces graphiques attendues.

Exécution des tests :

```powershell
python -m pytest -q
```

## 11. Installation et lancement

Depuis la racine du projet :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

L'application est ensuite accessible, généralement à l'adresse :

```text
http://localhost:8501
```

Pour vérifier les calculs sans interface, la démonstration peut être lancée avec :

```powershell
python walkthrough.py
```

Elle génère `demo_volatilite.html`, visible dans un navigateur.

## 12. Utilisation du dashboard

1. Sélectionner le titre.
2. Choisir la source : Yahoo Finance, CSV autorisé ou Simulation.
3. Définir l'historique de référence : 1, 3 ou 5 ans.
4. Définir la période affichée : 6, 12, 36 ou 60 mois.
5. Sélectionner une fenêtre de volatilité : 20, 60 ou 90 séances.
6. Sélectionner une date d'arrêt.
7. Lire d'abord la synthèse, puis approfondir dans les autres onglets.

Dans l'onglet **Synthèse**, le gérant peut identifier rapidement le régime de volatilité. Dans l'onglet **Analyse détaillée**, il peut comparer les horizons et consulter la distribution historique. Enfin, l'onglet **Qualité et méthode** permet d'évaluer la fiabilité des données.

## 13. Conclusion

Le projet fournit un prototype simple, reproductible et lisible pour analyser la volatilité réalisée d'une action européenne. Il combine des données de marché, des contrôles de qualité, des indicateurs financiers et des visualisations interactives.

La séparation entre chargement, qualité, indicateurs, risque et visualisation facilite les tests et les évolutions. Les principales évolutions possibles seraient l'ajournement vers un fournisseur professionnel, l'ajout d'une base de données, d'une comparaison inter-titres, d'indicateurs de marché supplémentaires ou d'un backtest de la classification du risque.
