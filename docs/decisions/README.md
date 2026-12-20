# Fiches de décision

Une fiche par décision qui concerne plus d'un bloc : on note **le contexte, le choix et ses conséquences**,
pour que personne n'ait à redemander « pourquoi on a fait ça ». Numérotation continue, jamais réutilisée.
Copier [TEMPLATE.md](TEMPLATE.md).

| # | Décision | Statut |
|---|---|---|
| [0001](0001-monolithe-modulaire.md) | Architecture en monolithe modulaire | Proposée |
| [0002](0002-contrats-figes.md) | Contrats figés à J2 dans un package partagé | Proposée |
| [0003](0003-documentation-obligatoire.md) | Journal obligatoire et contexte pour les assistants IA | Proposée |
| [0004](0004-un-modele-par-exercice.md) | Un modèle par exercice, une boîte à outils commune | Proposée |
| [0005](0005-frontend-nextjs.md) | Frontend en Next.js au lieu de Streamlit | Acceptée |
| [0006](0006-plan-de-deploiement.md) | Plan de déploiement : plateformes gratuites (Vercel, Hugging Face, Supabase, DagsHub) | Remplacée en partie par 0010 |
| [0007](0007-n8n-en-reserve.md) | n8n en réserve tant que le professeur ne le demande pas | Acceptée |
| [0008](0008-interface-des-modules-d-exercice.md) | Interface des modules d'exercice et contrôles communs de l'analyse | Acceptée |
| [0009](0009-analyse-qualite-sonarqube.md) | Analyse de la qualité du code avec SonarQube Cloud | Acceptée ; analyse par la CI proposée (M1.38) |
| [0010](0010-machine-virtuelle-azure.md) | API, base et vidéos sur une machine virtuelle Azure | Acceptée |
| [0011](0011-videos-du-bras-en-ligne.md) | Vidéos réelles du bras : vidéos libres de droits en attendant celles de l'équipe | Acceptée |
| [0012](0012-videos-du-squat-en-ligne.md) | Vidéos réelles du squat : vidéos libres de droits en attendant celles de l'équipe | Acceptée |
| [0013](0013-deploiement-par-executeur-github-sur-la-vm.md) | Déploiement continu par un exécuteur GitHub installé sur la VM | Proposée |
| [0014](0014-ssh-ouvert-a-toutes-les-adresses.md) | Port SSH de la VM ouvert à toutes les adresses, connexion par clé seule et fail2ban | Proposée |
| [0015](0015-regle-de-decision-par-exercice.md) | Règle de décision de `classify` : une par exercice | Proposée |
| [0016](0016-surveillance-prometheus-grafana.md) | Surveillance de l'API en ligne avec Prometheus et Grafana, sur la VM | Proposée |
