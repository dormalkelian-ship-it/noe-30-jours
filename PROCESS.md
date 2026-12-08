# Procédure quotidienne (préparation vers 16 h 38, validation de Kélian, publication 19 h, heure de Paris)

RÈGLE -1 : lire LECONS.md ; à la fin, y ajouter toute nouvelle erreur corrigée (1 ligne : erreur → bonne pratique).

RÈGLE 0 : regarder HISTOIRE.md avant tout. Si l'épisode du jour est déjà produit (statut « prêt » ou « programmé »
pour aujourd'hui), NE PAS en produire un nouveau : vérifier seulement que sa publication est bien programmée dans Buffer
et prévenir Kélian. Ne produire le Jour N que si le Jour N-1 a été publié la veille (environ 21 h de votes).
Le jour de publication, mettre aussi une story Instagram (Buffer, instagram type story, teaser vertical ≤ 15 s
« Nouvel épisode ! Jour N », fichier episodes/jour-XX-story.mp4).

1. Cloner ce dépôt. Moteur : `moteur/noe3/engine.py` (+ `moteur/noe2/noe.py` pour musique/bruitages 8-bit/sous-titres).
   Dépendances : python3, numpy, pillow, ffmpeg. Exemple d'épisode complet : `moteur/noe3/j1.py`.
2. Lire les commentaires du dernier épisode (Chrome de Kélian : TikTok @100jours.noe, Instagram @30jours.noe), compter les votes (A/B ou les mots proposés).
2b. LIRE RECETTE.md et l'appliquer à chaque épisode (accroche quiproquo OBLIGATOIRE chaque jour, accroche au VOUS, score du vote, vote en 1 MOT, rebondissement, légende type).
   Une fois par semaine : regarder 3-5 séries « tu choisis » qui marchent (TikTok/Insta) et compléter RECETTE.md.
3. Mettre à jour HISTOIRE.md (résultat du vote, état de Noé) et écrire l'épisode suivant (~60-75 s) :
   conséquence du choix, Noé drôle et réaliste (vraiment effrayé si danger), nouveau choix A/B difficile, narrateur pour le cadre/la règle.
4. Voix : ElevenLabs (Chrome de Kélian), Text to Speech, modèle Eleven v4, tags d'émotion ([terrified], [sighs]…),
   une génération par voix avec [long pause] entre répliques ; télécharger via le bouton du lecteur (MP3).
   Récupérer les fichiers dans le dossier Téléchargements (dossier connecté), découper avec ASR (`asr.py`) ou `split.py`.
   ÉCONOMISER LES CRÉDITS : musiques et bruitages dans `moteur/lib/` (Pixabay, voir LISEZMOI) et `moteur/noe3/vox/sfx_*.mp3`.
   Un son manquant : le prendre sur Pixabay (ou Freesound en CC0 uniquement) plutôt que de le générer sur ElevenLabs.
5. Rendre la vidéo (1080x1920), vérifier quelques images + transcription, déposer `episodes/jour-XX.mp4`, push.
6. Envoyer à Kélian la vidéo + légende + réponses aux commentaires prévues, et ATTENDRE SON « OK » explicite.
7. Après son OK : Buffer create_post (TikTok 6b1604155ead0a865d3c57cf, Instagram reel 6b16c5eb5ead0a865d45a9f7),
   isAiGenerated true, à 19 h (customScheduled) ou tout de suite s'il est plus tard ; puis réponses aux commentaires validées.
