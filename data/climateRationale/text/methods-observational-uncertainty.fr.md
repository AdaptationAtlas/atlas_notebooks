---
title: Incertitude observationnelle (bandes heuristiques)
---

Les estimations de précipitations ([CHIRPS v3](https://www.chc.ucsb.edu/data/chirps)) et de température ([CHIRTS-ERA5](https://www.chc.ucsb.edu/data/chirtsdaily)) sont des produits **déterministes** combinant satellite et stations au sol — aucun ne fournit de couche d'incertitude formelle par pixel. Pour rappeler aux lecteurs que les valeurs représentées portent une incertitude de mesure réelle, le graphique des Changements récents peut afficher des bandes indicatives (activables dans les contrôles du graphique) :

- **PTOT ± 10 %** — [Dinku et al. (2018), *QJRMS* 144:292–312](https://doi.org/10.1002/qj.3244) ; [Cattani et al. (2022), *J. Hydrometeorology*](https://doi.org/10.1175/JHM-D-21-0095.1). Le pourcentage de biais annuel à l'échelle des pays africains est typiquement inférieur à 10 %.
- **TMAX / TAVG ± 0,5 °C** — [Sheridan et al. (2022), *Climate* 10(7):98](https://doi.org/10.3390/cli10070098). Plage de biais journalier sur 7 des 8 sites africains divers étudiés.
- **TMIN ± 1,0 °C** — [Sheridan et al. (2022)](https://doi.org/10.3390/cli10070098). Biais chaud systématique de 0,6–2,3 °C sur les sites à stations modérées ; plus important près des grands plans d'eau et dans les zones tropicales de basse altitude, où des biais de 3 °C ou plus ont été documentés.

Pour le SPEI, la bande est supprimée (l'incertitude propagée en score z n'a pas de représentation défendable en une seule valeur). Ces bandes ne sont **pas** des intervalles de confiance statistiques. CHIRTS-ERA5 corrige le biais froid documenté d'ERA5 sur l'Afrique au moyen de la climatologie mensuelle CHIRTS ([Verdin et al., 2020](https://doi.org/10.1175/JCLI-D-19-0541.1)) ; la performance sous-jacente sur les anomalies journalières est héritée de la [réanalyse ERA5](https://www.ecmwf.int/en/forecasts/dataset/ecmwf-reanalysis-v5).

L'IC statistique sur la pente de tendance (voir sous-section précédente) reflète l'incertitude d'échantillonnage de la pente compte tenu des valeurs observées ; il **n'inclut pas** l'incertitude observationnelle sur ces valeurs. Les deux incertitudes sont indépendantes et complémentaires.
