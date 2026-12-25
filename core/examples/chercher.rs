//! cargo run --release --example chercher -- data/build/bj "godome" "cotonu" …
use std::time::Instant;

fn main() {
    let mut args = std::env::args().skip(1);
    let dossier = args.next().expect("dossier des données d'un pays");
    let mut a = adugbo::Adugbo::new();
    let t = Instant::now();
    a.load_dir(&dossier).expect("chargement");
    println!("chargé en {:?}", t.elapsed());
    for q in args {
        let t = Instant::now();
        let hits = a.autocomplete(&q, 5);
        let duree = t.elapsed();
        println!("\n« {q} » ({duree:?})");
        for h in hits {
            println!(
                "  {:.3}  {:12} {}",
                h.score,
                h.unit.code,
                a.breadcrumb(&h.unit.code).unwrap()
            );
        }
    }
}
