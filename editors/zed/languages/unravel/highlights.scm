[(line_comment) (block_comment)] @comment
[(string) (raw_string) (character)] @string
[(integer) (float)] @number
(boolean) @boolean
["fn" (keyword)] @keyword
(contract_keyword) @keyword
(proof_operator) @operator
(operator) @operator
(punctuation) @punctuation.delimiter
["(" ")" "[" "]" "{" "}"] @punctuation.bracket
(type) @type
(lifetime) @label
(macro) @function
(attribute (square (identifier) @attribute))
(function_item name: (identifier) @function)
((identifier) @variable.special (#eq? @variable.special "result"))
((identifier) @type (#match? @type "^[A-Z]"))
(_ (identifier) @function . (parentheses))
