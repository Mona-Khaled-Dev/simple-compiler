# simple-compiler
phases 1-3 of the compiler.

# Language Grammar

Notation: `→` means "can be replaced by", `|` means "or", `λ` is the empty string.
Lowercase names are non-terminals. Everything else (including `ID` and `num`) is a terminal.
The start symbol of Part B is `program`.

## Part A: Lexical rules (Phase 1, lexer)

```
ID      → letter IDB
IDB     → letter IDB | digit IDB | λ
num     → digit nums
nums    → digit nums | λ
letter  → a | b | ... | z | A | B | ... | Z | _
digit   → 0 | 1 | ... | 9
```

Reserved words: `int`  `for`  `if`  `return`
Operators: `=`  `+`  `-`  `*`  `/`  `<`  `>`  `<=`  `>=`  `==`  `!=`  `++`  `--`
Punctuation: `(`  `)`  `{`  `}`  `;`  `,`

## Part B: Syntax rules (Phase 2, parsers)

```
program       → function program | λ
function      → type ID ( params ) { body }
params        → type ID paramtail | λ
paramtail     → , type ID paramtail | λ
body          → statement body | λ
statement     → declaration | assignment ; | increment ; | decrement ;
              | call ; | ifstmt | floop | return_stmt
declaration   → type idlist ; | type ID = expression ;
idlist        → ID idlisttail
idlisttail    → , ID idlisttail | λ
type          → int
assignment    → ID = expression
increment     → ID ++
decrement     → ID --
ifstmt        → if ( condition ) { body }
floop         → for ( assignment ; condition ; update ) { body }
update        → increment | decrement | assignment
condition     → operand op operand
op            → < | > | <= | >= | == | !=
expression    → ID | num | subexpression | call
subexpression → operand arithop operand
operand       → num | ID | call
arithop       → + | - | * | /
call          → ID ( args )
args          → expression argtail | λ
argtail       → , expression argtail | λ
return_stmt   → return expression ;
```
