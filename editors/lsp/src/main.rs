// SPDX-License-Identifier: Apache-2.0
mod diagnostics;
use antt_lsp::{read_message, write_message};
use serde_json::{Value, json};
use std::{
    collections::HashMap,
    io,
    path::PathBuf,
    sync::{Arc, mpsc},
    thread,
    time::{Duration, Instant},
};

struct Document {
    text: Arc<str>,
    version: i64,
    due: Option<Instant>,
}

enum Event {
    Input(Value),
    Checked(String, Arc<str>, Vec<Value>),
    Closed(io::Result<()>),
}

fn read_input(tx: &mpsc::Sender<Event>) -> io::Result<()> {
    let mut input = io::stdin().lock();
    while let Some(bytes) = read_message(&mut input)? {
        let value = serde_json::from_slice(&bytes)?;
        if tx.send(Event::Input(value)).is_err() {
            break;
        }
    }
    Ok(())
}

fn publish(uri: &str, version: i64, diagnostics: Vec<Value>) -> io::Result<()> {
    write_message(
        &mut io::stdout().lock(),
        &json!({"jsonrpc":"2.0","method":"textDocument/publishDiagnostics",
      "params":{"uri":uri,"version":version,"diagnostics":diagnostics}}),
    )
}

fn main() -> io::Result<()> {
    let project = PathBuf::from(
        std::env::args_os()
            .nth(1)
            .ok_or_else(|| io::Error::other("usage: unravel-lsp <trusted Unravel checkout>"))?,
    )
    .canonicalize()?;
    if !project.join("editors/lsp/check.sh").is_file() {
        return Err(io::Error::other("invalid Unravel checkout"));
    }
    let mut parser = unravel_lsp::parser();
    let (tx, rx) = mpsc::channel();
    let reader = tx.clone();
    thread::spawn(move || {
        let _ = reader.send(Event::Closed(read_input(&reader)));
    });
    let mut docs: HashMap<String, Document> = HashMap::new();
    let mut running = false;
    let mut initialized = false;
    let mut shutdown = false;
    loop {
        // Coalesce rapid edits, with at most one compiler active. Queries stay responsive.
        let mut wait = Duration::from_secs(60);
        if !running
            && !shutdown
            && let Some((deadline, uri)) = docs
                .iter()
                .filter_map(|(uri, d)| d.due.map(|t| (t, uri.clone())))
                .min()
        {
            wait = deadline.saturating_duration_since(Instant::now());
            if wait.is_zero() {
                let doc = docs.get_mut(&uri).unwrap();
                doc.due = None;
                running = true;
                let (tx, text, project) = (tx.clone(), doc.text.clone(), project.clone());
                thread::spawn(move || {
                    let errors = diagnostics::check(&project, &text);
                    let _ = tx.send(Event::Checked(uri, text, errors));
                });
            }
        }
        let msg = match rx.recv_timeout(wait) {
            Ok(Event::Input(msg)) => msg,
            Ok(Event::Closed(result)) => return result,
            Ok(Event::Checked(uri, text, errors)) => {
                running = false;
                if !shutdown
                    && let Some(doc) = docs.get(&uri)
                    && Arc::ptr_eq(&doc.text, &text)
                {
                    publish(&uri, doc.version, errors)?;
                }
                continue;
            }
            Err(mpsc::RecvTimeoutError::Timeout) => continue,
            Err(_) => break,
        };
        let Some(method) = msg["method"].as_str() else {
            continue;
        };
        let params = &msg["params"];
        let file = &params["textDocument"];
        let uri = file["uri"].as_str().unwrap_or_default();
        if method == "exit" {
            return if shutdown {
                Ok(())
            } else {
                Err(io::Error::other("exit before shutdown"))
            };
        }
        if let Some(id) = msg.get("id") {
            let answer = match method {
                "initialize" if !initialized => {
                    initialized = true;
                    Ok(
                        json!({"serverInfo":{"name":"unravel-lsp","version":env!("CARGO_PKG_VERSION")},
                        "capabilities":{"positionEncoding":"utf-16","textDocumentSync":1,
                        "completionProvider":{},"hoverProvider":true,"definitionProvider":true}}),
                    )
                }
                _ if !initialized => Err((-32002, "Server not initialized")),
                _ if shutdown || method == "initialize" => Err((-32600, "Invalid server state")),
                "shutdown" => {
                    shutdown = true;
                    Ok(Value::Null)
                }
                "textDocument/completion" | "textDocument/hover" | "textDocument/definition" => {
                    if let Some(doc) = docs.get(uri)
                        && params["position"]["line"].is_u64()
                        && params["position"]["character"].is_u64()
                    {
                        Ok(unravel_lsp::query(
                            &mut parser,
                            &doc.text,
                            uri,
                            method,
                            &params["position"],
                        ))
                    } else {
                        Err((-32602, "Missing open document or position"))
                    }
                }
                _ => Err((-32601, "Method not found")),
            };
            let response = match answer {
                Ok(value) => json!({"jsonrpc":"2.0","id":id,"result":value}),
                Err((code, message)) => {
                    json!({"jsonrpc":"2.0","id":id,"error":{"code":code,"message":message}})
                }
            };
            write_message(&mut io::stdout().lock(), &response)?;
        } else if initialized && !shutdown && !uri.is_empty() {
            let text = match method {
                "textDocument/didOpen" => file["text"].as_str(),
                "textDocument/didChange" if docs.contains_key(uri) => params["contentChanges"]
                    .as_array()
                    .and_then(|a| a.last())
                    .filter(|v| v.get("range").is_none())
                    .and_then(|v| v["text"].as_str()),
                "textDocument/didClose" => {
                    if let Some(doc) = docs.remove(uri) {
                        publish(uri, doc.version, vec![])?;
                    }
                    None
                }
                _ => None,
            };
            if let (Some(text), Some(version)) = (text, file["version"].as_i64()) {
                if method == "textDocument/didChange" && docs[uri].version >= version {
                    continue;
                }
                docs.insert(
                    uri.into(),
                    Document {
                        text: Arc::from(text),
                        version,
                        due: Some(Instant::now() + Duration::from_millis(350)),
                    },
                );
            }
        }
    }
    Ok(())
}
