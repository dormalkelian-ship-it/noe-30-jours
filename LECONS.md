# Leçons apprises (erreurs à ne pas refaire) — à lire AVANT chaque épisode

## Technique / outils
- Ordi de Kélian : vérifier TOUT DE SUITE (device_list_dir sur Téléchargements) que le pont répond. Sinon, prévenir Kélian
  dès le début (appli Claude + Chrome ouverts, PC allumé, PAS en veille) ou lui demander de glisser les fichiers.
- Buffer : la publication immédiate (shareNow) a été bloquée → programmer en customScheduled à +10 min.
  Les vidéos passent par les liens raw GitHub (un artifact Claude ne donne pas de lien mp4 direct).
- Chrome : les captures d'écran échouent si la fenêtre n'est pas au premier plan → lire le DOM (get_page_text / javascript).
  Puzzle anti-robot TikTok : ne jamais le résoudre ; recharger la page, souvent il disparaît.
- Découpage des voix : utiliser asr.py (horodatage des mots), pas les silences (trop peu fiable).
- ElevenLabs : télécharger via le bouton du lecteur (MP3), pas via le menu de l'historique.

## Vidéo
- Toujours regarder des images à 0,5 s, 1,5 s, 3,5 s puis tout l'épisode : textes qui se chevauchent (accroche vs tags),
  soleil la nuit, décor troué, objets qui ressemblent à un mur.
- Marche : les jambes doivent alterner (une levée pendant que l'autre est au sol). Vérifier sur 2 images.
- Mixage : aucun bruitage ne doit couvrir la voix (raccourcir et faire un fondu).
- Sous-titres : ne pas y mettre les didascalies (TOUSSE, RIRE…).
- Pseudos des votants : recopiés EXACTEMENT comme dans les commentaires.

## Conseils à Kélian
- Avant de changer un horaire, vérifier ce qui en dépend (les votes ont besoin de temps → préparation à 16 h 38).
- « Veille » ≠ « écran éteint » : en veille, le pont ne marche plus.

## Papi Gérard (3D)
- ElevenLabs peut être déconnecté : se reconnecter avec « Sign in with Google » (session Google de Kélian), jamais de mot de passe.
- Voix Papi Gerard et Monique = Voice Design (350 crédits chacune, déjà créées : ne pas refaire). Narrateur = « Guillaume - Narrator » (bibliothèque, bouton « Utiliser la voix »).
- Blender (pip bpy) : Cycles CPU ~10-20 s/image à 540x960 → plans fixes + variantes bouche/clignement, puis montage compose.py.
- Ne jamais mettre de texte sur le visage : titres/compteur/choix sous le menton (y ≥ 1080).
- Mur derrière la caméra : vérifier qu'aucun décor ne bloque une caméra (cam « back » vs « wide »).
- Papi Gérard : passé en 2D (moteur voxel + gerard.py + scenes2d.py + compose2d.py) car la 3D Blender ne permettait que des plans fixes. Rendu 2D animé ≈ 2 min pour 60 s.
- Papi Gérard : style final = 2D cartoon (cartoon.py) pixelisé façon jordan.glowup (réduction /8 + 40 couleurs + agrandissement NEAREST), HUD de stats (abonnés réels, confiance, style), coupe toutes les 1,5-3 s avec whoosh, emojis, BAM, écrans de téléphone plein cadre, choix en écran partagé VS. Script : compose_cartoon.py.
- TikTok web : les modifs de profil (photo, bio) s'affichent avec ~1 min de retard ; ne pas re-saisir. Nom d'affichage modifiable 1 fois / 7 jours (Papi : possible à partir du 16/12). Chrome est maintenant connecté au TikTok de Papi : lire les commentaires de Noé via les pages publiques ou vidIQ.
- Durée minimale 61 s pour TOUTES les vidéos (Noé et Papi) : TikTok ne rémunère que les vidéos de plus d'une minute. Le Jour 3 de Noé faisait 58 s : rallonger la fin.
