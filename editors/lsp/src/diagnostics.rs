// SPDX-License-Identifier: Apache-2.0
use antt_lsp::LineIndex;
use serde_json::{Value, json};
use std::{
    io::{self, Write},
    path::Path,
    process::{Command, Stdio},
};
use unravel_lsp::modules::Snapshot;

fn compile(project: &Path, doc: &Snapshot) -> io::Result<std::process::Output> {
    let mut child = Command::new("/usr/bin/timeout")
        .args(["-k", "2s", "15s", "/bin/bash", "editors/lsp/check.sh"])
        .current_dir(project)
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .stdin(Stdio::piped())
        .stdout(Stdio::null())
        .stderr(Stdio::piped())
        .spawn()?;
    let mut inputs = std::collections::BTreeMap::new();
    inputs.insert("__root", &*doc.text);
    for (name, module) in &doc.modules {
        if module.available {
            inputs.insert(name.as_str(), &module.text);
        }
    }
    let sent = {
        let mut writer = io::BufWriter::new(child.stdin.take().unwrap());
        serde_json::to_writer(&mut writer, &inputs)
            .map_err(io::Error::other)
            .and_then(|()| writer.flush())
    };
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

pub fn check(project: &Path, doc: &Snapshot) -> Vec<Value> {
    let src = &doc.text;
    if src.len() > 1024 * 1024 {
        return vec![notice("Live checks support up to 1 MiB.")];
    }
    if let Some(reason) = &doc.issue {
        return vec![notice(reason)];
    }
    let output = match compile(project, doc) {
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
            "Could not resolve a module. Live checks support direct .u siblings.",
        )];
    }
    if let Some(place) = report
        .lines()
        .find_map(|s| s.trim().strip_prefix("--> /src/"))
    {
        return vec![notice(&format!(
            "Dependency {place}: {}",
            report.lines().next().unwrap_or_default()
        ))];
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
        let Some(location) = lines.find_map(|s| s.trim().strip_prefix("--> /src/__root.u:")) else {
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
