# adugbo (Rust)

Le moteur d'Adugbo : un seul code, utilisé par toutes les versions (Python, JavaScript, PHP, serveur HTTP).

```rust
let mut a = adugbo::Adugbo::new();
a.load_dir("data/build/bj")?;

a.children("BJ03");                 // les 8 communes de l'Atlantique
a.ancestors("BJ030104040");         // Godomey, Abomey-Calavi, Atlantique, Bénin
a.breadcrumb("BJ030104040");        // "Atlantique > Abomey-Calavi > Godomey > Togoudo"
```

Les fonctions prévues sont listées dans [`spec/FONCTIONS.md`](../spec/FONCTIONS.md), et le format des données dans [`spec/FORMAT.md`](../spec/FORMAT.md). Chaque fonction est vérifiée sur les cas partagés de [`spec/tests/cas.json`](../spec/tests/cas.json) (`cargo test`, après `make donnees`).

Licence : MIT ou Apache-2.0, au choix.
