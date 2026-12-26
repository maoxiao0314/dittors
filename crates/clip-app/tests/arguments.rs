use std::process::Command;

#[test]
fn gui_arguments_exit_before_profile_or_display_initialization() -> std::io::Result<()> {
    let dir = tempfile::tempdir()?;
    let root = dir.path().join("unused");
    for (arg, code, contains) in [
        ("--version", 0, env!("CARGO_PKG_VERSION")),
        ("--help", 0, "--data-dir"),
        ("--bogus", 2, "--help"),
        ("--data-dir", 2, "--data-dir"),
    ] {
        let out = Command::new(env!("CARGO_BIN_EXE_dittors"))
            .env("DITTORS_DATA_DIR", &root)
            .arg(arg)
            .output()?;
        assert_eq!(out.status.code(), Some(code), "{arg}");
        let text = String::from_utf8_lossy(if code == 0 { &out.stdout } else { &out.stderr });
        assert!(text.contains(contains), "{arg}: {text}");
        assert!(!root.exists());
    }
    Ok(())
}
