# Bibliothèque de sons réutilisables

Source : Pixabay (licence Pixabay : utilisation gratuite, commerciale autorisée, sans attribution obligatoire,
usage sur les réseaux sociaux autorisé). Récupérés le 08/12/2026. Fichier d'origine entre parenthèses.

## Musiques de fond (`musique/`)
- aventure.mp3 — début d'épisode, exploration (AtlasAudio « Adventure »)
- tension.mp3 — danger, nuit, bête (AtlasAudio « Suspense Tension »)
- triste-piano.mp3 — moment dur, blessure, solitude (leberch « Sad Piano »)
- comique.mp3 — gags, Pince, échecs drôles (STAROSTIN « Comedy Cartoon Funny Background Music »)
- ile-tropicale.mp3 — moments calmes sur la plage (The_Mountain « Tropical Island »)

## Bruitages (`sfx/`)
feu-allumage, feu-de-camp, grillons-nuit, mouettes, battements-coeur, grognement-bete, croquer,
pas-sable, boire-gorgee, ventre-gargouille, vent-fort, orage-pluie, jungle-oiseaux, branche-casse,
boing-comique, eclaboussure. Plus les bruitages ElevenLabs du Jour 1 dans `../noe3/vox/sfx_*.mp3`
(cabine, alarme, réacteur, crash, sous l'eau, vague, ambiance plage).

Utilisation dans le moteur : ajouter des entrées dans `beds(ep)` (voir j1.py) avec file, t0, t1, vol, fin, fout.
Garder la musique sous les voix (vol 0.25-0.4) ; la musique chiptune 8-bit peut être coupée via music_env.
Freesound : seulement des sons en CC0 si un son précis manque.
