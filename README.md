# Flagrant
Jeu de tir nerveux à la première personne, solo contre des bots ou en ligne. Création originale, faite avec Godot 4.3.

## Jouer
Télécharge `Flagrant-Windows.zip` dans les **Releases**, décompresse, lance `Flagrant.exe`.
Windows peut afficher un avertissement au premier lancement (jeu non signé) : « Informations complémentaires » puis « Exécuter quand même ».

## Jouer en ligne
1. Quand l'hôte lance la partie, le jeu demande à sa box d'ouvrir le port tout seul (l'UPnP doit être activé sur la box). L'adresse à donner s'affiche dans le menu Pause. Si la box refuse, ouvrir à la main le port **24570 en UDP** vers son PC. Autoriser Flagrant dans le pare-feu Windows.
2. Il choisit « Héberger pour les copains » et lance.
3. Les copains choisissent « Rejoindre une partie » et tapent son adresse IP publique (ou l'IP locale sur le même réseau).
Tout le monde doit avoir la même version. Les bots laissent leur place aux copains qui arrivent.

## Commandes d'origine
| Action | Clavier / souris | Xbox | PlayStation |
|---|---|---|---|
| Bouger / viser | ZQSD / souris | Sticks | Sticks |
| Sauter, double saut | Espace | A | Croix |
| Esquive éclair | Maj | B | Rond |
| Se baisser / glisser | Ctrl | Clic stick droit | R3 |
| Tirer / zoom | Clic gauche / droit | RT / LT | R2 / L2 |
| Bombe | E | X | Carré |
| Changer d'arme | Molette ou 1 à 8 | LB / RB | L1 / R1 |
| Dernière arme | A | Y | Triangle |
| Scores / pause | Tab / Échap | Vue / Menu | Create / Options |

## Pour modifier
Les modèles, textures et sons sont rangés dans `paquets/` : décompresse tous les zips à la racine du projet avant de l'ouvrir dans Godot 4.3.
`tools/` contient les outils qui fabriquent tout : `gen_maps.py` (plans et contrôle des sauts), `gen_tex.py` (matières et enseignes), `gen_world.py` (décors et lumière), `gen_chars.py` (personnages et armes), `gen_assets.py` (sons), puis `bake.gd` (conversion pour Godot).
Tests : `godot --headless --path . -- --selftest` et `godot --headless --fixed-fps 60 --path . -- --jumptest`

Polices Poppins et Archivo Black : licence SIL Open Font License 1.1 (openfontlicense.org).
