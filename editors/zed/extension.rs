// SPDX-License-Identifier: Apache-2.0
use zed_extension_api as zed;

struct Unravel;

impl zed::Extension for Unravel {
    fn new() -> Self {
        Self
    }

    fn language_server_command(
        &mut self,
        _: &zed::LanguageServerId,
        _: &zed::Worktree,
    ) -> zed::Result<zed::Command> {
        // Resolve the installed server at build time, never from an opened workspace.
        Ok(zed::Command {
            command: env!("WSL_EXE").into(),
            args: vec![
                "-d".into(),
                "Ubuntu".into(),
                "--exec".into(),
                env!("UNRAVEL_LSP_PATH").into(),
                env!("UNRAVEL_PROJECT").into(),
            ],
            env: Default::default(),
        })
    }
}

zed::register_extension!(Unravel);
