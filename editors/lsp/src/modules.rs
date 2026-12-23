// SPDX-License-Identifier: Apache-2.0
use std::{collections::BTreeMap, fs, path::PathBuf, sync::Arc};
use tree_sitter::Parser;
use url::Url;

pub struct Module {
    pub uri: String,
    pub available: bool,
    pub text: Arc<str>,
}

pub struct Snapshot {
    pub text: Arc<str>,
    pub modules: BTreeMap<String, Module>,
    pub issue: Option<String>,
}

fn local_path(url: &Url) -> Option<PathBuf> {
    if url.scheme() != "file" || url.host().is_some() {
        return None;
    }
    let path = url.to_file_path().ok()?;
    // Windows Zed sends a drive URI to the Linux server running under WSL.
    let raw = path.to_str()?;
    let bytes = raw.as_bytes();
    if bytes.len() >= 4 && bytes[1].is_ascii_alphabetic() && &bytes[2..4] == b":/" {
        return Some(PathBuf::from(format!(
            "/mnt/{}/{}",
            (bytes[1] as char).to_ascii_lowercase(),
            &raw[4..]
        )));
    }
    Some(path)
}

pub fn same_file(a: &str, b: &str) -> bool {
    if a == b {
        return true;
    }
    let path = |s| Url::parse(s).ok().and_then(|u| local_path(&u));
    matches!((path(a), path(b)), (Some(left), Some(right)) if left == right)
}

impl Snapshot {
    pub fn load(
        parser: &mut Parser,
        uri: &str,
        text: Arc<str>,
        open: impl Fn(&str) -> Option<Arc<str>>,
    ) -> Self {
        let mut snapshot = Self {
            text,
            modules: BTreeMap::new(),
            issue: None,
        };
        let mut remaining = 1024 * 1024usize;
        let Ok(base) = Url::parse(uri) else {
            return snapshot;
        };
        if snapshot.text.len() > remaining || local_path(&base).is_none() {
            return snapshot;
        }
        let Some(tree) = parser.parse(&*snapshot.text, None) else {
            return snapshot;
        };
        let nodes = crate::children(tree.root_node());
        for group in nodes.windows(3) {
            let name = crate::text(group[1], &snapshot.text);
            if crate::text(group[0], &snapshot.text) != "mod"
                || group[1].kind() != "identifier"
                || crate::text(group[2], &snapshot.text) != ";"
            {
                continue;
            }
            if snapshot.modules.len() >= 32 {
                snapshot.issue = Some("At most 32 direct modules are supported.".into());
                break;
            }
            if !name.is_ascii() || name == "__root" {
                snapshot.issue = Some(format!("Unsupported module name: {name}"));
                continue;
            }
            let Ok(sibling) = base.join(&format!("{name}.u")) else {
                snapshot.issue = Some(format!("Invalid module path: {name}"));
                continue;
            };
            let Some(path) = local_path(&sibling) else {
                snapshot.issue = Some(format!("Expected a local module: {name}"));
                continue;
            };
            if same_file(uri, sibling.as_str()) {
                snapshot.issue = Some(format!("Module {name} refers to its own file."));
                continue;
            }
            // Never silently select .u when the driver's file_in would reject two files.
            if [
                path.with_extension("rt"),
                path.with_extension("rs"),
                path.with_extension("").join("mod.rs"),
            ]
            .iter()
            .any(|p| p.try_exists().unwrap_or(true))
            {
                snapshot.issue = Some(format!(
                    "Resolve competing .rt, .rs or mod.rs files for {name}.u."
                ));
                continue;
            }
            // Remember even unresolved imports so opening the module can refresh its caller.
            let content = open(sibling.as_str()).or_else(|| {
                let meta = fs::symlink_metadata(&path).ok()?;
                if !meta.is_file() || meta.len() > remaining as u64 {
                    return None;
                }
                fs::read_to_string(path).ok().map(Arc::from)
            });
            let content = content.filter(|s| s.len() <= remaining);
            let available = content.is_some();
            if !available {
                snapshot.issue = Some(format!(
                    "Cannot read {name}.u. Use direct .u siblings totalling at most 1 MiB."
                ));
            }
            let content = content.unwrap_or_default();
            remaining -= content.len();
            snapshot.modules.insert(
                name.to_owned(),
                Module {
                    available,
                    uri: sibling.into(),
                    text: content,
                },
            );
        }
        snapshot
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn windows_and_linux_uris() {
        assert!(same_file(
            "file:///e%3A/demo%20folder/a.u",
            "file:///mnt/e/demo%20folder/a.u"
        ));
        assert!(!same_file("file:///E:/demo/a.u", "file:///E:/other/a.u"));
        assert!(local_path(&Url::parse("file://server/share/a.u").unwrap()).is_none());
    }
}
