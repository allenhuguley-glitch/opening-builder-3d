//! Where the shared "Opening Builder Models" folder is on this computer. The person moved it from Dropbox to
//! iCloud Drive (12/22/2026); the Master Document Index and saved PDFs stay in Dropbox (find_documents in lib.rs).
use std::path::{Path, PathBuf};

pub const MODELS: &str = "Opening Builder Models";

/// iCloud Drive's "Claude" folder: Mac, then iCloud for Windows.
pub fn icloud_claude(home: &Path) -> Vec<PathBuf> {
  vec![
    home.join("Library").join("Mobile Documents").join("com~apple~CloudDocs").join("Claude"),
    home.join("iCloudDrive").join("Claude"),
  ]
}

/// The models folder in use. A folder that already holds the shared library (_library/machines) wins, iCloud before
/// Dropbox, so the program keeps using Dropbox until the library itself has been copied to iCloud and never starts a
/// second, empty library beside a full one. With no library anywhere: iCloud's models folder if it is there, else
/// Dropbox's "Claude Master".
pub fn pick_models_dir(icloud_claude: &[PathBuf], dropbox_claude_master: &[PathBuf]) -> Option<PathBuf> {
  let ic: Vec<PathBuf> = icloud_claude.iter().map(|p| p.join(MODELS)).collect();
  let db: Vec<PathBuf> = dropbox_claude_master.iter().map(|p| p.join(MODELS)).collect();
  let has_library = |p: &&PathBuf| p.join("_library").join("machines").is_dir();
  ic.iter().chain(&db).find(has_library)
    .or_else(|| ic.iter().find(|p| p.is_dir()))
    .or_else(|| db.iter().find(|p| p.parent().is_some_and(|c| c.is_dir())))
    .cloned()
}

/// A computer's own library file. Its name never has a space (see `clean` in lib.rs), so sync services' conflict
/// copies ("x 2.json" from iCloud, "x (… conflicted copy …).json" from Dropbox) and hidden files are left out.
pub fn is_machine_file(name: &str) -> bool {
  name.ends_with(".json") && !name.contains(' ') && !name.starts_with('.')
}

#[cfg(test)]
mod tests {
  use super::*;
  use std::fs::create_dir_all;

  /// A fresh home folder: (home, iCloud Claude folders, Dropbox Claude Master folders)
  fn home(name: &str) -> (PathBuf, Vec<PathBuf>, Vec<PathBuf>) {
    let h = std::env::temp_dir().join(format!("obm-folders-{}-{name}", std::process::id()));
    let _ = std::fs::remove_dir_all(&h);
    create_dir_all(&h).unwrap();
    let ic = icloud_claude(&h);
    let db = vec![h.join("Dropbox").join("Claude Master")];
    (h, ic, db)
  }
  fn library(models: &Path) { create_dir_all(models.join("_library").join("machines")).unwrap(); }

  #[test]
  fn library_copied_to_icloud_wins_over_dropbox() {
    let (_h, ic, db) = home("both");
    library(&ic[0].join(MODELS)); library(&db[0].join(MODELS));
    assert_eq!(pick_models_dir(&ic, &db), Some(ic[0].join(MODELS)));
  }
  #[test]
  fn dropbox_stays_in_use_until_the_library_is_copied() {
    let (_h, ic, db) = home("half");
    create_dir_all(ic[0].join(MODELS)).unwrap(); library(&db[0].join(MODELS));
    assert_eq!(pick_models_dir(&ic, &db), Some(db[0].join(MODELS)));
  }
  #[test]
  fn icloud_is_used_when_dropbox_has_no_library() {
    let (_h, ic, db) = home("new");
    create_dir_all(ic[0].join(MODELS)).unwrap(); create_dir_all(&db[0]).unwrap();
    assert_eq!(pick_models_dir(&ic, &db), Some(ic[0].join(MODELS)));
  }
  #[test]
  fn dropbox_only_and_nothing() {
    let (_h, ic, db) = home("old");
    assert_eq!(pick_models_dir(&ic, &db), None);
    create_dir_all(&db[0]).unwrap();
    assert_eq!(pick_models_dir(&ic, &db), Some(db[0].join(MODELS)));
  }
  #[test]
  fn windows_icloud_folder() {
    let (_h, ic, db) = home("win");
    library(&ic[1].join(MODELS)); library(&db[0].join(MODELS));
    assert_eq!(pick_models_dir(&ic, &db), Some(ic[1].join(MODELS)));
  }
  #[test]
  fn conflict_copies_are_not_computers() {
    assert!(is_machine_file("MacBookAir-1a2b.json"));
    assert!(!is_machine_file("MacBookAir-1a2b 2.json"));
    assert!(!is_machine_file("MacBookAir-1a2b (conflicted copy).json"));
    assert!(!is_machine_file(".MacBookAir-1a2b.tmp"));
    assert!(!is_machine_file(".MacBookAir-1a2b.json.icloud"));
  }
}
