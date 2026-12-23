// SPDX-License-Identifier: Apache-2.0
use antt_lsp::LineIndex;
use serde_json::{Value, json};
use std::{
    io::{self, Write},
    path::Path,
    process::{Command, Stdio},
};

fn compile(project: &Path, src: &str) -> io::Result<std::process::Output> {
    let mut child = Command::new("/usr/bin/timeout")
        .args(["-k", "2s", "15s", "/bin/bash", "editors/lsp/check.sh"])
        .current_dir(project)
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .stdin(Stdio::piped())
        .stdout(Stdio::null())
        .stderr(Stdio::piped())
        .spawn()?;
    let sent = child.stdin.take().unwrap().write_all(src.as_bytes());
    let output = child.wait_with_output()?;
    if output.status.success() {
        sent?;
    }
    Ok(output)
}

fn notice(message: &str) -> Value {
    json!({"source":"Unravel LSP", "severity":3,"message":message,
           "range":LineIndex::new("").range_json(0,0)})
}

pub fn check(project: &Path, src: &str) -> Vec<Value> {
    if src.len() > 1024 * 1024 {
        return vec![notice("Live checks support up to 1 MiB.")];
    }
    let output = match compile(project, src) {
        Ok(result) => result,
        Err(e) => return vec![notice(&format!("Cannot start Unravel check: {e}"))],
    };
    if output.status.success() {
        return Vec::new();
    }
    let report = String::from_utf8_lossy(&output.stderr);
    let diagnostics = parse(src, &report);
    if !diagnostics.is_empty() {
        return diagnostics;
    }
    // A library file is valid without an executable entry point.
    if report.trim()
        == "error: `app::main` must be defined in the crate's root, with no parameters and no `async`"
        && !src.contains("fn main")
    {
        return Vec::new();
    }
    if report.contains("can't read /src/") {
        return vec![notice(
            "Live checks cover a single file. Use Run to compile its sibling modules.",
        )];
    }
    let reason = report
        .lines()
        .next()
        .unwrap_or("compiler timed out or stopped");
    vec![notice(&format!("Check incomplete: {reason}"))]
}

fn parse(src: &str, report: &str) -> Vec<Value> {
    let index = LineIndex::new(src);
    let mut results = Vec::new();
    for block in report.split("\n\n") {
        let mut lines = block.lines();
        let Some(msg) = lines.next().and_then(|s| s.strip_prefix("error: ")) else {
            continue;
        };
        let Some(location) = lines.find_map(|s| s.trim().strip_prefix("--> /src/main.u:")) else {
            continue;
        };
        let Some((row, col)) = location.split_once(':') else {
            continue;
        };
        let (Ok(row), Ok(col)) = (row.parse::<usize>(), col.parse::<usize>()) else {
            continue;
        };
        let (base, end) = index.line_span(row.saturating_sub(1));
        let width = lines
            .find_map(|s| s.trim().strip_prefix('|')?.trim().strip_prefix('^'))
            .map_or(1, |tail| 1 + tail.chars().take_while(|&c| c == '^').count());
        // Compiler columns count Unicode scalars, LSP uses UTF-16 code units.
        let offset = |n| {
            src[base..end]
                .char_indices()
                .nth(n)
                .map_or(end, |(i, _)| base + i)
        };
        let start = col.saturating_sub(1);
        results.push(json!({"source":"Unravel","severity":1,"message":msg,
            "range":index.range_json(offset(start),offset(start+width))}));
    }
    results
}
