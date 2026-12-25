//! cargo run --release --example localiser -- data/build/bj 6.4071 2.3345
use std::time::Instant;

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let mut m = adugbo::Adugbo::new();
    m.load_dir(&a[0]).expect("chargement");
    let (lat, lon): (f64, f64) = (a[1].parse().unwrap(), a[2].parse().unwrap());
    let t = Instant::now();
    let l = m.locate(lat, lon);
    let d = t.elapsed();
    match l {
        None => println!("hors des pays chargés ({d:?})"),
        Some(l) => {
            let u = l.unit().unwrap();
            println!("{} ({d:?})", m.breadcrumb(&u.code).unwrap());
            if let Some(n) = l.nearest {
                println!("à {:.0} m du centre de {}", n.distance_m, n.unit.name);
            }
        }
    }
}
