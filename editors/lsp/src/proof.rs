// SPDX-License-Identifier: Apache-2.0
//! Materialize only trusted .u inputs for a manual proof build. Never copy
//! build rules, shell scripts or configuration from an opened project.
use std::{env, fs, io, path::Path, sync::Arc};
use unravel_lsp::{modules::Snapshot, parser};
use url::Url;

const RULE: &str = r#"load("//bazel:rules.bzl", "rattle_binary")
rattle_binary(name = "app", tags = ["manual"])
"#;

pub fn prepare(input: &Path, destination: &Path) -> io::Result<()> {
    let input = input.canonicalize()?;
    if input.extension().is_none_or(|x| x != "u")
        || !input.is_file()
        || input.metadata()?.len() > 1024 * 1024
    {
        return Err(io::Error::other("Choose a saved .u program up to 1 MiB."));
    }
    let uri = Url::from_file_path(&input).map_err(|_| io::Error::other("invalid source path"))?;
    let source = Arc::from(fs::read_to_string(input)?);
    let snapshot = Snapshot::load(&mut parser(), uri.as_str(), source, |_| None);
    if let Some(reason) = snapshot.issue {
        return Err(io::Error::other(reason));
    }
    if snapshot.modules.contains_key("main") {
        return Err(io::Error::other(
            "Module main.u would collide with the proof entry point.",
        ));
    }
    fs::create_dir(destination)?;
    let src = destination.join("src");
    fs::create_dir(&src)?;
    fs::write(src.join("main.u"), &*snapshot.text)?;
    for (name, module) in snapshot.modules {
        fs::write(src.join(format!("{name}.u")), &*module.text)?;
    }
    let proofs = destination.join("proofs");
    fs::create_dir(&proofs)?;
    fs::write(
        proofs.join("Lib.antt"),
        include_str!("../../../rattle/examples/unravel_verified/proofs/Lib.antt"),
    )?;
    fs::write(destination.join("BUILD.bazel"), RULE)?;
    Ok(())
}

pub fn run() -> io::Result<()> {
    let mut args = env::args_os().skip(2);
    let (Some(input), Some(output), None) = (args.next(), args.next(), args.next()) else {
        return Err(io::Error::other(
            "usage: unravel-lsp --proof-package INPUT NEW_PACKAGE",
        ));
    };
    prepare(Path::new(&input), Path::new(&output))
}
