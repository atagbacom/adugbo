//! Le moteur Adugbo en WebAssembly.
//!
//! Pas de wasm-bindgen : le module exporte quelques fonctions sur des
//! entiers, et tout passe en JSON par [`adugbo::api::call_json`]. La couche
//! JavaScript (`bindings/js/core/index.js`) écrit les textes dans la mémoire
//! du module et relit la réponse.
//!
//! | export | rôle |
//! |---|---|
//! | `adugbo_alloc(n) -> ptr` | réserve `n` octets pour un texte à transmettre |
//! | `adugbo_free(ptr, n)` | les libère |
//! | `adugbo_new() -> id` | crée un moteur vide |
//! | `adugbo_drop(id)` | le détruit |
//! | `adugbo_call(id, f, nf, a, na) -> n` | appelle la fonction `f` (UTF-8) avec les arguments `a` (JSON) ; la réponse fait `n` octets |
//! | `adugbo_result() -> ptr` | adresse de la dernière réponse |
//!
//! Les textes `f` et `a` sont libérés par `adugbo_call`.

use std::cell::RefCell;

use adugbo::{api, Adugbo};

thread_local! {
    static MOTEURS: RefCell<Vec<Option<Adugbo>>> = const { RefCell::new(Vec::new()) };
    static REPONSE: RefCell<Vec<u8>> = const { RefCell::new(Vec::new()) };
}

#[no_mangle]
pub extern "C" fn adugbo_alloc(n: usize) -> *mut u8 {
    let mut v = Vec::<u8>::with_capacity(n.max(1));
    let p = v.as_mut_ptr();
    std::mem::forget(v);
    p
}

/// # Safety
/// `p` et `n` doivent venir d'un même appel à [`adugbo_alloc`].
#[no_mangle]
pub unsafe extern "C" fn adugbo_free(p: *mut u8, n: usize) {
    drop(Vec::from_raw_parts(p, 0, n.max(1)));
}

#[no_mangle]
pub extern "C" fn adugbo_new() -> u32 {
    MOTEURS.with_borrow_mut(|m| {
        m.push(Some(Adugbo::new()));
        (m.len() - 1) as u32
    })
}

#[no_mangle]
pub extern "C" fn adugbo_drop(id: u32) {
    MOTEURS.with_borrow_mut(|m| {
        if let Some(x) = m.get_mut(id as usize) {
            *x = None;
        }
    });
}

unsafe fn texte(p: *mut u8, n: usize) -> String {
    let v = Vec::from_raw_parts(p, n, n.max(1));
    String::from_utf8(v).unwrap_or_else(|e| String::from_utf8_lossy(e.as_bytes()).into_owned())
}

/// # Safety
/// `f`/`nf` et `a`/`na` doivent venir de [`adugbo_alloc`] et contenir `nf` et `na` octets écrits.
#[no_mangle]
pub unsafe extern "C" fn adugbo_call(
    id: u32,
    f: *mut u8,
    nf: usize,
    a: *mut u8,
    na: usize,
) -> usize {
    let fonction = texte(f, nf);
    let args = texte(a, na);
    let r = MOTEURS.with_borrow_mut(|m| match m.get_mut(id as usize) {
        Some(Some(moteur)) => api::call_json(moteur, &fonction, &args),
        _ => r#"{"error":"moteur détruit ou inconnu"}"#.to_string(),
    });
    REPONSE.with_borrow_mut(|v| {
        *v = r.into_bytes();
        v.len()
    })
}

#[no_mangle]
pub extern "C" fn adugbo_result() -> *const u8 {
    REPONSE.with_borrow(|v| v.as_ptr())
}

#[cfg(test)]
mod tests {
    use super::*;

    unsafe fn appel(id: u32, f: &str, a: &str) -> String {
        let ecrire = |s: &str| {
            let p = adugbo_alloc(s.len());
            std::ptr::copy_nonoverlapping(s.as_ptr(), p, s.len());
            p
        };
        let n = adugbo_call(id, ecrire(f), f.len(), ecrire(a), a.len());
        String::from_utf8(std::slice::from_raw_parts(adugbo_result(), n).to_vec()).unwrap()
    }

    #[test]
    fn aller_retour() {
        unsafe {
            let id = adugbo_new();
            assert_eq!(appel(id, "countries", ""), r#"{"ok":[]}"#);
            assert_eq!(appel(id, "get", r#"{"code":"BJ"}"#), r#"{"ok":null}"#);
            assert!(appel(id, "nope", "{}").contains("fonction inconnue"));
            adugbo_drop(id);
            assert!(appel(id, "countries", "").contains("détruit"));
        }
    }
}
