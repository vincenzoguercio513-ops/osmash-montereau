# O'Smash Montereau — site vitrine

Site statique (HTML/CSS/JS sans dépendance) du restaurant **O'Smash**, smash burgers au 15 rue Jean Jaurès, 77130 Montereau-Fault-Yonne.

- `index.html` : accueil (technique du smash, signatures, formule menu, avis, horaires, accès)
- `carte.html` : carte complète illustrée, avec bascule des prix « burger seul / en menu »
- `data/carte.json` : **toute la carte, les prix et les horaires**. Après modification, lancer `python build.py` puis pousser.

## Déploiement

Hébergé sur Render (Static Site, plan gratuit) : aucune commande de build, dossier publié `.`. Chaque push sur `main` redéploie le site.

## Crédits

Photos d'illustration : [Unsplash](https://unsplash.com) (licence Unsplash). Icônes inspirées de [Lucide](https://lucide.dev) (ISC).
