// SPDX-License-Identifier: Apache-2.0
use antt_lsp::LineIndex;
use serde_json::{Value, json};
use tree_sitter::{Node, Parser};
use tree_sitter_language::LanguageFn;

unsafe extern "C" {
    fn tree_sitter_unravel() -> *const ();
}

pub fn parser() -> Parser {
    let mut parser = Parser::new();
    // The build script links this exact generated parser, with Tree-sitter ABI 14.
    let language = unsafe { LanguageFn::from_raw(tree_sitter_unravel) };
    parser
        .set_language(&language.into())
        .expect("Unravel grammar ABI");
    parser
}

const BUILTINS: &[(&str, &str, i32)] = &[
    ("fn", "Declare a function", 14),
    ("let", "Bind a value", 14),
    ("mut", "Mutable binding", 14),
    ("return", "Return a value", 14),
    ("mod", "Declare a module", 14),
    ("pub", "Public visibility", 14),
    ("struct", "Declare a structure", 14),
    ("enum", "Declare an enumeration", 14),
    ("match", "Match a pattern", 14),
    ("if", "Conditional expression", 14),
    ("else", "Alternative branch", 14),
    ("use", "Import a name", 14),
    ("requires", "Precondition required of the caller", 14),
    ("ensures", "Postcondition established on return", 14),
    ("ghost", "Proof-only declaration", 14),
    ("unconfined", "Allows effects such as standard output", 14),
    ("total", "Requests a termination proof", 14),
    ("println!", "Print a line to standard output", 3),
    ("u8", "Unsigned 8-bit integer (0..=255)", 7),
    ("u32", "Unsigned 32-bit integer", 7),
    ("bool", "true or false", 7),
];

fn text<'a>(node: Node, src: &'a str) -> &'a str {
    &src[node.byte_range()]
}

pub mod modules;
use std::collections::BTreeMap;

fn children(node: Node) -> Vec<Node> {
    let mut cursor = node.walk();
    node.named_children(&mut cursor)
        .filter(|n| !matches!(n.kind(), "line_comment" | "block_comment"))
        .collect()
}

#[derive(Clone)]
struct Symbol {
    kind: i32,
    detail: String,
    location: Value,
    ty: Option<String>,
}
type Symbols = BTreeMap<String, Symbol>;

fn location(uri: &str, lines: &LineIndex, name: Node) -> Value {
    json!({"uri":uri,"range":lines.range_json(name.start_byte(),name.end_byte())})
}

fn functions(node: Node, src: &str, uri: &str, public_only: bool) -> Symbols {
    let lines = LineIndex::new(src);
    let mut entries = Symbols::new();
    let nodes = children(node);
    for (i, child) in nodes.iter().enumerate() {
        if child.kind() != "function_item"
            || (public_only && (i == 0 || text(nodes[i - 1], src) != "pub"))
        {
            continue;
        }
        let Some(name) = child.child_by_field_name("name") else {
            continue;
        };
        let end = children(*child)
            .into_iter()
            .find(|n| matches!(n.kind(), "contract" | "block"))
            .map_or(child.end_byte(), |n| n.start_byte());
        let header = src[child.start_byte()..end].trim();
        let ty = header
            .rsplit_once("->")
            .map(|(_, t)| t.trim().to_string())
            .filter(|s| !s.is_empty());
        entries.insert(
            text(name, src).into(),
            Symbol {
                kind: 3,
                detail: header.to_owned(),
                ty,
                location: location(uri, &lines, name),
            },
        );
    }
    entries
}

// Infer only expressions whose entire shape we recognize. Leave contextual
// integer literals and compound expressions for the compiler.
fn infer(
    expr: &[Node],
    src: &str,
    entries: &Symbols,
    exports: &BTreeMap<String, Symbols>,
) -> Option<String> {
    match expr {
        [value] => match value.kind() {
            "boolean" => Some("bool".into()),
            "character" if !text(*value, src).starts_with('b') => Some("char".into()),
            "integer" => [
                "u8", "u16", "u32", "u64", "u128", "usize", "i8", "i16", "i32", "i64", "i128",
                "isize",
            ]
            .into_iter()
            .find(|suffix| text(*value, src).ends_with(suffix))
            .map(str::to_string),
            "identifier" => entries
                .get(text(*value, src))
                .filter(|s| s.kind == 6)?
                .ty
                .clone(),
            _ => None,
        },
        [.., args] if args.kind() == "parentheses" => {
            let parts = &expr[..expr.len() - 1];
            let function = match parts {
                [name] => entries.get(text(*name, src))?,
                [module, a, b, name] if text(*a, src) == ":" && text(*b, src) == ":" => {
                    exports.get(text(*module, src))?.get(text(*name, src))?
                }
                _ => return None,
            };
            if function.kind == 3 && !function.detail.split('(').next()?.contains('<') {
                function.ty.clone()
            } else {
                None
            }
        }
        _ => None,
    }
}

fn bindings(
    root: Node,
    src: &str,
    uri: &str,
    at: usize,
    entries: &mut Symbols,
    exports: &BTreeMap<String, Symbols>,
) {
    let lines = LineIndex::new(src);
    let mut scope = Some(root);
    while let Some(node) = scope {
        let nodes = children(node);
        scope = nodes
            .iter()
            .copied()
            .find(|n| n.start_byte() <= at && at < n.end_byte());
        let add = |id: Node, ty: Option<String>, label: &str, entries: &mut Symbols| {
            let name = text(id, src).to_string();
            let detail = ty
                .as_ref()
                .map_or_else(|| label.to_owned(), |t| format!("{name}: {t}"));
            entries.insert(
                name,
                Symbol {
                    kind: 6,
                    detail,
                    ty,
                    location: location(uri, &lines, id),
                },
            );
        };
        if node.kind() == "function_item"
            && let Some(params) = nodes.iter().find(|n| n.kind() == "parentheses")
        {
            for arg in children(*params).split(|n| text(*n, src) == ",") {
                if let [.., id, colon, ty] = arg
                    && id.kind() == "identifier"
                    && text(*colon, src) == ":"
                {
                    add(*id, Some(text(*ty, src).into()), "parameter", entries);
                }
            }
        }
        if node.kind() != "block" {
            continue;
        }
        for statement in nodes.split_inclusive(|n| text(*n, src) == ";") {
            if statement.last().is_none_or(|n| text(*n, src) != ";") {
                continue;
            }
            let Some(start) = statement.iter().position(|&n| text(n, src) == "let") else {
                continue;
            };
            let rest = &statement[start + 1..statement.len() - 1];
            let rest = if rest.first().is_some_and(|n| text(*n, src) == "mut") {
                &rest[1..]
            } else {
                rest
            };
            let Some((&id, tail)) = rest.split_first() else {
                continue;
            };
            if id.kind() != "identifier" {
                continue;
            }
            if statement.last().is_some_and(|n| n.end_byte() > at)
                && !(id.start_byte() <= at && at <= id.end_byte())
            {
                continue;
            }
            let ty = match tail {
                [colon, t, rest @ ..] if text(*colon, src) == ":" => {
                    let end = rest
                        .iter()
                        .find(|n| text(**n, src) == "=")
                        .map_or(statement.last().unwrap().start_byte(), |n| n.start_byte());
                    Some(src[t.start_byte()..end].trim().into())
                }
                [eq, expr @ ..] if text(*eq, src) == "=" => infer(expr, src, entries, exports),
                _ => None,
            };
            add(id, ty, "local binding", entries);
        }
    }
}

pub fn query(
    parser: &mut Parser,
    doc: &modules::Snapshot,
    uri: &str,
    method: &str,
    pos: &Value,
) -> Value {
    let src = &*doc.text;
    let lines = LineIndex::new(src);
    let at = lines.offset(
        pos["line"].as_u64().unwrap_or_default() as u32,
        pos["character"].as_u64().unwrap_or_default() as u32,
    );
    let Some(tree) = parser.parse(src, None) else {
        return Value::Null;
    };
    let root = tree.root_node();
    let leaf = root
        .descendant_for_byte_range(at.saturating_sub(1), at)
        .unwrap_or(root);
    let completion = method == "textDocument/completion";
    if matches!(
        leaf.kind(),
        "line_comment" | "block_comment" | "string" | "raw_string" | "character"
    ) && (at < leaf.end_byte() || leaf.kind() == "line_comment")
    {
        return if completion { json!([]) } else { Value::Null };
    }
    let mut exports = BTreeMap::new();
    for (name, m) in &doc.modules {
        if let Some(tree) = parser.parse(&*m.text, None) {
            exports.insert(
                name.clone(),
                functions(tree.root_node(), &m.text, &m.uri, true),
            );
        }
    }
    let word = |c: char| c.is_alphanumeric() || c == '_' || c == '!';
    let start = src[..at].trim_end_matches(word).len();
    let end = src.len() - src[at..].trim_start_matches(word).len();
    let mut entries = Symbols::new();
    if let Some(before) = src[..start].strip_suffix("::") {
        let module = &before[before.trim_end_matches(word).len()..];
        entries = exports.remove(module).unwrap_or_default();
    } else {
        for &(label, detail, kind) in BUILTINS {
            entries.insert(
                label.into(),
                Symbol {
                    kind,
                    detail: detail.into(),
                    ty: None,
                    location: Value::Null,
                },
            );
        }
        for group in children(root).windows(6) {
            let [kw, module, a, b, name, end] = group else {
                continue;
            };
            if text(*kw, src) == "use"
                && text(*a, src) == ":"
                && text(*b, src) == ":"
                && text(*end, src) == ";"
                && let Some(sym) = exports
                    .get(text(*module, src))
                    .and_then(|m| m.get(text(*name, src)))
            {
                entries.insert(text(*name, src).into(), sym.clone());
            }
        }
        entries.extend(functions(root, src, uri, false));
        bindings(root, src, uri, at, &mut entries, &exports);
    }
    if completion {
        return Value::Array(
            entries
                .into_iter()
                .filter(|(label, _)| label.starts_with(&src[start..at]))
                .map(|(label, s)| json!({"label":label,"kind":s.kind,"detail":s.detail}))
                .collect(),
        );
    }
    let Some(symbol) = entries.remove(&src[start..end]) else {
        return Value::Null;
    };
    if method == "textDocument/hover" {
        return json!({"contents":{"kind":"plaintext","value":symbol.detail},"range":lines.range_json(start,end)});
    }
    symbol.location
}
