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

pub fn query(parser: &mut Parser, src: &str, uri: &str, method: &str, pos: &Value) -> Value {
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

    let mut entries = std::collections::BTreeMap::new();
    for &(name, detail, kind) in BUILTINS {
        entries.insert(name, (kind, detail, None));
    }
    // Restrict bindings to the enclosing function and blocks along the cursor path.
    let mut scope = Some(root);
    while let Some(node) = scope {
        let mut cursor = node.walk();
        let children: Vec<_> = node
            .named_children(&mut cursor)
            .filter(|n| !matches!(n.kind(), "line_comment" | "block_comment"))
            .collect();
        let mut next = None;
        for (i, &child) in children.iter().enumerate() {
            let contains = child.start_byte() <= at && at <= child.end_byte();
            if contains {
                next = Some(child);
            }
            if child.kind() == "function_item" {
                if let Some(name) = child.child_by_field_name("name") {
                    let end = child
                        .child_by_field_name("body")
                        .map_or(child.end_byte(), |b| b.start_byte());
                    entries.insert(
                        text(name, src),
                        (3, src[child.start_byte()..end].trim(), Some(name)),
                    );
                }
                if contains
                    && let Some(params) = child.named_child(1).filter(|n| n.kind() == "parentheses")
                {
                    let mut cursor = params.walk();
                    for arg in params.named_children(&mut cursor) {
                        if arg.kind() == "identifier"
                            && arg.next_sibling().is_some_and(|n| text(n, src) == ":")
                        {
                            entries.insert(text(arg, src), (6, "parameter", Some(arg)));
                        }
                    }
                }
            }
            if child.kind() == "keyword" && text(child, src) == "let" {
                let mut rest = children[i + 1..].iter().copied();
                if let Some(id) = rest.find(|n| text(*n, src) != "mut")
                    && id.kind() == "identifier"
                    && id.end_byte() < at
                {
                    entries.insert(text(id, src), (6, "local binding", Some(id)));
                }
            }
        }
        scope = next;
    }

    let word = |c: char| c.is_alphanumeric() || c == '_' || c == '!';
    let start = src[..at].trim_end_matches(word).len();
    if completion {
        let items = entries
            .into_iter()
            .filter(|(label, _)| label.starts_with(&src[start..at]))
            .map(|(label, (kind, detail, _))| json!({"label":label,"kind":kind,"detail":detail}))
            .collect();
        return Value::Array(items);
    }
    let end = src.len() - src[at..].trim_start_matches(word).len();
    let Some((_, detail, definition)) = entries.get(&src[start..end]) else {
        return Value::Null;
    };
    if method == "textDocument/hover" {
        return json!({"contents":{"kind":"plaintext","value":detail},"range":lines.range_json(start,end)});
    }
    definition.map_or(
        Value::Null,
        |n| json!({"uri":uri,"range":lines.range_json(n.start_byte(),n.end_byte())}),
    )
}
