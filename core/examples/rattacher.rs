//! Rattache des lignes « département;commune;arrondissement;village », comme dans un fichier Excel.
//! cargo run --release --example rattacher -- data/build/bj "Atlantique;Abomey Calavy;Godome;Togoudo"
use std::collections::BTreeMap;

fn main() {
    let mut args = std::env::args().skip(1);
    let mut a = adugbo::Adugbo::new();
    a.load_dir(args.next().expect("dossier des données"))
        .expect("chargement");
    for ligne in args {
        let niveaux: BTreeMap<u8, String> = ligne
            .split(';')
            .enumerate()
            .map(|(i, t)| (i as u8 + 1, t.to_string()))
            .collect();
        let m = a.match_hierarchy(&niveaux, None);
        let lieu = m
            .code
            .as_deref()
            .and_then(|c| a.breadcrumb(c))
            .unwrap_or_default();
        let etat = if m.consistent { "ok" } else { "INCOHÉRENT" };
        println!(
            "{ligne}\n  → {} {lieu} [{etat}]",
            m.code.unwrap_or_default()
        );
        for i in &m.issues {
            println!("    ! {i}");
        }
    }
}
