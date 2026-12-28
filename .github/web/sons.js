// Moteur audio de la version navigateur : joue les sons avec l'API Web Audio, dans un fil
// séparé de celui du jeu. Il est commandé par jeu/mixeur_web.py.

window.moteur_audio = (() => {
    // Deux sorties : la pause fige les bruitages, pas la musique.
    const bruitages = new AudioContext()
    const musique = new AudioContext()

    const sons = {}             // nom du fichier -> son décodé
    const en_cours = new Map()  // numéro -> { source, gain } des bruitages en train d'être joués
    let numero = 0
    let morceau = null          // { source, gain } de la musique

    function lancer(sortie, nom, volume, repetitions, a_la_fin) {
        const source = sortie.createBufferSource()
        source.buffer = sons[nom]
        source.loop = repetitions < 0
        source.onended = a_la_fin
        const gain = sortie.createGain()
        gain.gain.value = volume
        source.connect(gain).connect(sortie.destination)
        source.start()
        return { source, gain }
    }

    // Un volume changé d'un coup ferait un petit clic : on y va en quelques millisecondes.
    function regler_gain(sortie, son, volume) {
        son.gain.gain.setTargetAtTime(volume, sortie.currentTime, 0.01)
    }

    // Chemins de tous les .ogg d'un dossier et de ses sous-dossiers. FS : les fichiers du jeu,
    // que pygbag garde dans la mémoire de la page.
    function chercher_sons(dossier) {
        return FS.readdir(dossier).filter((nom) => nom !== "." && nom !== "..").flatMap((nom) => {
            const chemin = dossier + "/" + nom
            if (FS.isDir(FS.stat(chemin).mode)) return chercher_sons(chemin)
            return nom.endsWith(".ogg") ? [chemin] : []
        })
    }

    return {
        // Décode tous les sons du jeu
        async charger(dossier) {
            await Promise.all(chercher_sons(dossier).map(async (chemin) => {
                const nom = chemin.split("/").pop()
                try {
                    sons[nom] = await bruitages.decodeAudioData(FS.readFile(chemin).slice().buffer)
                } catch (erreur) {
                    console.warn("Son illisible :", nom, erreur)     // il restera muet
                }
            }))
            this.pret = 1
        },
        pret: 0,            // passe à 1 quand tout est décodé

        // À appeler pendant un clic : sans action du joueur, le navigateur refuse le son.
        autoriser() { bruitages.resume(); musique.resume() },

        jouer(nom, volume, repetitions) {
            if (!sons[nom]) return 0
            const n = ++numero
            en_cours.set(n, lancer(bruitages, nom, volume, repetitions, () => en_cours.delete(n)))
            return n
        },
        joue_encore(n) { return en_cours.has(n) ? 1 : 0 },
        regler(n, volume) {
            if (en_cours.has(n)) regler_gain(bruitages, en_cours.get(n), volume)
        },
        // Baisse le son jusqu'au silence en `duree` ms, puis l'arrête
        eteindre(n, duree) {
            if (!en_cours.has(n)) return
            const { source, gain } = en_cours.get(n)
            const debut = bruitages.currentTime, fin = debut + duree / 1000
            gain.gain.cancelScheduledValues(debut)
            gain.gain.setValueAtTime(gain.gain.value, debut)
            gain.gain.linearRampToValueAtTime(0, fin)
            source.stop(fin)
        },
        pause() { bruitages.suspend() },
        reprendre() { bruitages.resume() },
        arreter_tout() {
            for (const { source } of en_cours.values()) source.stop()
            en_cours.clear()
        },

        jouer_musique(nom, volume, repetitions) {
            this.arreter_musique()
            if (!sons[nom]) return
            const nouveau = lancer(musique, nom, volume, repetitions,
                                   () => { if (morceau === nouveau) morceau = null })
            morceau = nouveau
        },
        regler_musique(volume) { if (morceau) regler_gain(musique, morceau, volume) },
        arreter_musique() { if (morceau) morceau.source.stop(); morceau = null },
        musique_joue() { return morceau ? 1 : 0 },
    }
})()
