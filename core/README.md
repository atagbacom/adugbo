# adugbo (Rust)

Le moteur d'Adugbo : un seul code, utilisé par toutes les versions (Python, JavaScript, PHP, serveur HTTP). Ses trois dépendances sont légères (`serde`, `serde_json`, `unicode-normalization`), plus `regex-lite` pour la validation des adresses.

```rust
use adugbo::{Adugbo, SearchOptions, Style};

let mut a = Adugbo::new();
a.load_dir("data/build/bj")?;

// Navigation
a.children("BJ03");                         // les 8 communes de l'Atlantique
a.breadcrumb("BJ030104040");                // "Atlantique > Abomey-Calavi > Godomey > Togoudo"

// Recherche tolérante aux fautes (≈ 2 ms)
let r = a.search("godome", &SearchOptions { level: Some(3), ..Default::default() });
assert_eq!(r[0].unit.name, "Godomey");

// GPS → lieu (< 0,3 ms)
let l = a.locate(6.4071, 2.3345).unwrap();  // (latitude, longitude)
assert_eq!(l.unit().unwrap().name, "Togoudo");

// Rattachement d'une ligne de fichier
let ligne = [(1, "Atlantique"), (2, "Abomey Calavy"), (3, "Godome")]
    .into_iter().map(|(n, t)| (n, t.to_string())).collect();
assert_eq!(a.match_hierarchy(&ligne, None).code.as_deref(), Some("BJ030104"));

// Adresse
let mut adr = a.address("BJ030104040").unwrap();
adr.landmark = Some("2e von après la pharmacie, portail bleu".into());
assert!(a.validate(&adr).is_empty());
println!("{}", a.format(&adr, Style::Label));
```

Les exemples se lancent avec `cargo run --release --example <nom> -- data/build/bj …` :

- `chercher "godome" "cotonu"` ;
- `localiser 6.4071 2.3345` ;
- `rattacher "Atlantique;Abomey Calavy;Godome;Togoudo"`.

Les fonctions sont décrites dans [`spec/FONCTIONS.md`](../spec/FONCTIONS.md), et le format des données dans [`spec/FORMAT.md`](../spec/FORMAT.md). Les cas partagés de [`spec/tests/cas.json`](../spec/tests/cas.json) tournent avec `cargo test`, après `make donnees`.

Licence : MIT ou Apache-2.0, au choix.
