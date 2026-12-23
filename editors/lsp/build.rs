// SPDX-License-Identifier: Apache-2.0
use std::{env, path::PathBuf, process::Command};

fn main() {
    let grammar = "../zed/grammar.js";
    println!("cargo:rerun-if-changed={grammar}");
    let out = PathBuf::from(env::var_os("OUT_DIR").unwrap());
    let result = Command::new("tree-sitter")
        .args(["generate", "--abi", "14", "--js-runtime", "native", "-o"])
        .arg(&out)
        .arg(grammar)
        .status()
        .expect("install Tree-sitter CLI 0.27.3");
    assert!(result.success(), "Unravel parser generation failed");
    cc::Build::new()
        .include(&out)
        .file(out.join("parser.c"))
        .compile("unravel");
}
