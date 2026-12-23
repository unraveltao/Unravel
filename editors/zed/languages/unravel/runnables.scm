((source_file
  (function_item name: (identifier) @run))
  (#eq? @run "main")
  (#set! tag unravel-main))

((source_file
  (function_item
    name: (identifier) @_name
    (contract (contract_keyword) @run)))
  (#eq? @_name "main")
  (#eq? @run "ensures")
  (#set! tag unravel-verify))
